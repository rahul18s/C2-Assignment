from __future__ import annotations

from dataclasses import dataclass, field

from ska.agent.graph import build_agent_graph, run_ask
from ska.agent.llm import ChatClient, FakeChatClient, get_chat_client
from ska.config import Settings, get_settings
from ska.eval.answer_key import EvalCase, load_eval_cases
from ska.eval.scoring import (
    answer_text_matches,
    citation_list_matches,
    refusal_matches,
)
from ska.knowledge.service import KnowledgeService
from ska.retrieval.index_factory import open_vector_index
from ska.retrieval.store import VectorIndex


@dataclass
class AgentResult:
    case: EvalCase
    answer_ok: bool
    citation_ok: bool
    refused: bool
    answer: str
    citations: list[str]


@dataclass
class AgentSummary:
    answerable_total: int
    answerable_pass: int
    refusal_total: int
    refusal_pass: int
    results: list[AgentResult] = field(default_factory=list)

    @property
    def answer_accuracy(self) -> float:
        return self.answerable_pass / self.answerable_total if self.answerable_total else 0.0

    @property
    def refusal_accuracy(self) -> float:
        return self.refusal_pass / self.refusal_total if self.refusal_total else 0.0


def run_agent_eval(
    cases: list[EvalCase] | None = None,
    *,
    settings: Settings | None = None,
    service: KnowledgeService | None = None,
    llm: ChatClient | None = None,
    index: VectorIndex | None = None,
    use_fake_llm: bool = False,
) -> AgentSummary:
    cfg = settings or get_settings()
    all_cases = cases or load_eval_cases()

    if service is None:
        vector = index or open_vector_index(cfg, use_fake_embedder=True)
        service = KnowledgeService(settings=cfg, index=vector)

    chat = llm
    if chat is None:
        chat = FakeChatClient() if use_fake_llm or cfg.ska_use_fake_llm else get_chat_client()

    graph = build_agent_graph(service=service, llm=chat, settings=cfg)

    results: list[AgentResult] = []
    answer_pass = 0
    answer_total = 0
    refusal_pass = 0
    refusal_total = 0

    for case in all_cases:
        try:
            response = run_ask(
                case.api_key,
                case.question,
                service=service,
                llm=chat,
                settings=cfg,
                graph=graph,
            )
        except Exception as exc:  # noqa: BLE001 — eval harness
            results.append(
                AgentResult(
                    case=case,
                    answer_ok=False,
                    citation_ok=False,
                    refused=False,
                    answer=f"ERROR: {exc}",
                    citations=[],
                )
            )
            if case.kind == "answer":
                answer_total += 1
            else:
                refusal_total += 1
            continue

        if case.kind == "refusal":
            refusal_total += 1
            ok = refusal_matches(response.answer)
            refusal_pass += int(ok)
            results.append(
                AgentResult(
                    case=case,
                    answer_ok=ok,
                    citation_ok=True,
                    refused=response.refused,
                    answer=response.answer,
                    citations=response.citation_strings(),
                )
            )
            continue

        answer_total += 1
        ans_ok = answer_text_matches(case.expected_answer, response.answer)
        cite_ok = citation_list_matches(case.expected_citation, response.citation_strings())
        passed = ans_ok and cite_ok
        answer_pass += int(passed)
        results.append(
            AgentResult(
                case=case,
                answer_ok=ans_ok,
                citation_ok=cite_ok,
                refused=response.refused,
                answer=response.answer,
                citations=response.citation_strings(),
            )
        )

    return AgentSummary(
        answerable_total=answer_total,
        answerable_pass=answer_pass,
        refusal_total=refusal_total,
        refusal_pass=refusal_pass,
        results=results,
    )