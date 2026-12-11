from __future__ import annotations

from dataclasses import dataclass, field

from ska.access.keys import resolve_team
from ska.config import Settings, get_settings
from ska.eval.answer_key import EvalCase, load_eval_cases
from ska.eval.scoring import retrieval_hit_at_k, retrieval_subsection_hit_at_k
from ska.ingest.chunk_builder import build_corpus_chunks
from ska.ingest.models import ChunkGranularity
from ska.retrieval.embeddings import DeterministicFakeEmbedder, get_embedder
from ska.retrieval.search import search_knowledge
from ska.retrieval.store import VectorIndex


@dataclass
class RetrievalResult:
    case: EvalCase
    hit_at_5: bool
    subsection_hit_at_5: bool
    top_doc_ids: list[str] = field(default_factory=list)
    top_section_ids: list[str] = field(default_factory=list)


@dataclass
class RetrievalSummary:
    granularity: ChunkGranularity
    total: int
    hit_at_5: int
    subsection_hit_at_5: int
    results: list[RetrievalResult] = field(default_factory=list)

    @property
    def hit_rate(self) -> float:
        return self.hit_at_5 / self.total if self.total else 0.0

    @property
    def subsection_hit_rate(self) -> float:
        return self.subsection_hit_at_5 / self.total if self.total else 0.0


def build_index_for_granularity(
    granularity: ChunkGranularity,
    *,
    settings: Settings | None = None,
    use_fake_embedder: bool = True,
    index_dir=None,
) -> VectorIndex:
    from pathlib import Path

    cfg = settings or get_settings()
    root = index_dir or (cfg.ska_index_dir.parent / f"eval_{granularity.value}")
    if isinstance(root, str):
        root = Path(root)

    chunks = build_corpus_chunks(cfg.ska_corpus_dir, granularity)
    embedder = (
        DeterministicFakeEmbedder()
        if use_fake_embedder
        else get_embedder(use_fake=False)
    )
    index = VectorIndex(root, granularity, embedder)
    index.rebuild(chunks)
    return index


def run_retrieval_eval(
    cases: list[EvalCase] | None = None,
    *,
    granularity: ChunkGranularity = ChunkGranularity.section,
    settings: Settings | None = None,
    index: VectorIndex | None = None,
    use_fake_embedder: bool = True,
) -> RetrievalSummary:
    cfg = settings or get_settings()
    all_cases = cases or load_eval_cases()
    answer_cases = [c for c in all_cases if c.kind == "answer"]

    vector_index = index or build_index_for_granularity(
        granularity, settings=cfg, use_fake_embedder=use_fake_embedder
    )

    results: list[RetrievalResult] = []
    hits = 0
    sub_hits = 0

    for case in answer_cases:
        team = resolve_team(case.api_key, settings=cfg)
        search_hits = search_knowledge(team, case.question, vector_index, limit=5)
        hit5 = retrieval_hit_at_k(search_hits, case, k=5)
        sub5 = retrieval_subsection_hit_at_k(search_hits, case, k=5)
        hits += int(hit5)
        sub_hits += int(sub5)
        results.append(
            RetrievalResult(
                case=case,
                hit_at_5=hit5,
                subsection_hit_at_5=sub5,
                top_doc_ids=[h.doc_id for h in search_hits[:5]],
                top_section_ids=[h.section_id for h in search_hits[:5]],
            )
        )

    return RetrievalSummary(
        granularity=granularity,
        total=len(answer_cases),
        hit_at_5=hits,
        subsection_hit_at_5=sub_hits,
        results=results,
    )