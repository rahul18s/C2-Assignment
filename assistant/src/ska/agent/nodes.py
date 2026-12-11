from __future__ import annotations

from typing import Literal

from ska.access.keys import resolve_team
from ska.agent.llm import ChatClient
from ska.agent.prompts import ANSWER_PROMPT, REWRITE_PROMPT, SYSTEM_PROMPT
from ska.agent.response import REFUSAL_ANSWER
from ska.agent.state import AgentState
from ska.config import Settings
from ska.knowledge.service import KnowledgeService


def make_retrieve_node(service: KnowledgeService):
    def retrieve(state: AgentState) -> dict:
        query = state.get("query") or state["question"]
        hits = service.search_knowledge(state["api_key"], query, limit=5)
        return {
            "query": query,
            "hits": [
                {
                    "doc_id": h.doc_id,
                    "title": h.title,
                    "section_id": h.section_id,
                    "section_title": h.section_title,
                    "snippet": h.snippet,
                    "score": h.score,
                    "subsection_id": h.subsection_id,
                    "chapter_title": h.chapter_title,
                }
                for h in hits
            ],
        }

    return retrieve


def grade_route(state: AgentState, *, threshold: float) -> Literal["rewrite", "generate", "refuse"]:
    hits = state.get("hits") or []
    rewritten = bool(state.get("query_rewritten"))

    if not hits:
        return "refuse" if rewritten else "rewrite"

    top_score = max(float(h.get("score", 0.0)) for h in hits)
    if top_score < threshold:
        return "refuse" if rewritten else "rewrite"
    return "generate"


def make_rewrite_node(llm: ChatClient):
    def rewrite_query(state: AgentState) -> dict:
        user = f"Question: {state['question']}"
        payload = llm.complete_json(system=f"{SYSTEM_PROMPT}\n\n{REWRITE_PROMPT}", user=user)
        new_query = str(payload.get("query", state["question"])).strip() or state["question"]
        return {"query": new_query, "query_rewritten": True}

    return rewrite_query


def make_generate_node(llm: ChatClient):
    def generate_answer(state: AgentState) -> dict:
        context = _format_context(state.get("hits") or [])
        user = f"{ANSWER_PROMPT}\n\nQuestion: {state['question']}\n\nExcerpts:\n{context}"
        payload = llm.complete_json(system=SYSTEM_PROMPT, user=user)
        return _payload_to_state(payload)

    return generate_answer


def refuse_answer(_state: AgentState) -> dict:
    return {
        "answer": REFUSAL_ANSWER,
        "citations": [],
        "refused": True,
    }


def bootstrap_state(api_key: str, question: str, settings: Settings) -> AgentState:
    team = resolve_team(api_key, settings=settings)
    return {
        "api_key": api_key,
        "question": question.strip(),
        "query": question.strip(),
        "team": team,
        "query_rewritten": False,
        "hits": [],
        "citations": [],
        "refused": False,
    }


def _format_context(hits: list[dict]) -> str:
    blocks: list[str] = []
    for index, hit in enumerate(hits, start=1):
        heading = hit.get("section_title", "")
        if hit.get("subsection_id") and hit.get("chapter_title"):
            heading = f"{hit['chapter_title']}, {hit['subsection_id']}"
        blocks.append(
            f"[{index}] {hit.get('title')} | {heading} | score={hit.get('score')}\n{hit.get('snippet')}"
        )
    return "\n\n".join(blocks)


def _payload_to_state(payload: dict) -> dict:
    if payload.get("refuse"):
        return refuse_answer({})

    answer = str(payload.get("answer", "")).strip()
    if not answer or answer.lower() in {"i don't know", "i do not know"}:
        return refuse_answer({})

    raw_citations = payload.get("citations") or []
    citations: list[dict[str, str]] = []
    for item in raw_citations:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        section = str(item.get("section", "")).strip()
        if title and section:
            citations.append({"title": title, "section": section})

    if not citations:
        return refuse_answer({})

    return {"answer": answer, "citations": citations, "refused": False}