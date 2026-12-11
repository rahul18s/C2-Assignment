from __future__ import annotations

from functools import partial

from langgraph.graph import END, START, StateGraph

from ska.access.errors import AuthenticationError
from ska.agent.llm import ChatClient, get_chat_client
from ska.agent.nodes import (
    bootstrap_state,
    grade_route,
    make_generate_node,
    make_retrieve_node,
    make_rewrite_node,
    refuse_answer,
)
from ska.agent.response import AskResponse, Citation
from ska.agent.state import AgentState
from ska.audit.logger import log_ask_outcome
from ska.config import Settings, get_settings
from ska.knowledge.service import KnowledgeService


def build_agent_graph(
    *,
    service: KnowledgeService | None = None,
    llm: ChatClient | None = None,
    settings: Settings | None = None,
):
    cfg = settings or get_settings()
    knowledge = service or KnowledgeService(settings=cfg)
    chat = llm or get_chat_client(use_fake=False)
    threshold = cfg.ska_relevance_threshold

    graph = StateGraph(AgentState)
    graph.add_node("retrieve", make_retrieve_node(knowledge))
    graph.add_node("rewrite_query", make_rewrite_node(chat))
    graph.add_node("generate_answer", make_generate_node(chat))
    graph.add_node("refuse", refuse_answer)

    route = partial(grade_route, threshold=threshold)
    graph.add_edge(START, "retrieve")
    graph.add_conditional_edges(
        "retrieve",
        route,
        {
            "rewrite": "rewrite_query",
            "generate": "generate_answer",
            "refuse": "refuse",
        },
    )
    graph.add_edge("rewrite_query", "retrieve")
    graph.add_edge("generate_answer", END)
    graph.add_edge("refuse", END)
    return graph.compile()


def run_ask(
    api_key: str | None,
    question: str,
    *,
    service: KnowledgeService | None = None,
    llm: ChatClient | None = None,
    settings: Settings | None = None,
    graph=None,
) -> AskResponse:
    cfg = settings or get_settings()
    agent = graph or build_agent_graph(service=service, llm=llm, settings=cfg)

    try:
        initial = bootstrap_state(api_key or "", question, cfg)
    except AuthenticationError:
        log_ask_outcome(team=None, question=question, outcome="unauthorized", refused=True, settings=cfg)
        raise

    final: AgentState = agent.invoke(initial)
    response = _state_to_response(final)
    doc_ids = [str(h.get("doc_id", "")) for h in final.get("hits") or [] if h.get("doc_id")]
    log_ask_outcome(
        team=final.get("team"),  # type: ignore[arg-type]
        question=question,
        outcome="refused" if response.refused else "answered",
        refused=response.refused,
        doc_ids=doc_ids or None,
        settings=cfg,
    )
    return response


def _state_to_response(state: AgentState) -> AskResponse:
    citations = [
        Citation(title=c["title"], section=c["section"]) for c in state.get("citations") or []
    ]
    return AskResponse(
        answer=state.get("answer", ""),
        citations=citations,
        refused=bool(state.get("refused")),
        query_rewritten=bool(state.get("query_rewritten")),
    )