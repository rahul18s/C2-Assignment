from __future__ import annotations

from dataclasses import dataclass, field

from ska.config import Settings, get_settings
from ska.eval.answer_key import EvalCase, handbook_experiment_cases, load_eval_cases
from ska.eval.retrieval_eval import build_index_for_granularity, run_retrieval_eval
from ska.ingest.models import ChunkGranularity


@dataclass
class ChunkingComparison:
    section_hit_at_5: float
    section_subsection_hit_at_5: float
    subsection_hit_at_5: float
    subsection_subsection_hit_at_5: float
    section_only_better: list[int] = field(default_factory=list)
    subsection_only_better: list[int] = field(default_factory=list)


def run_chunking_experiment(
    *,
    settings: Settings | None = None,
    use_fake_embedder: bool = True,
    cases: list[EvalCase] | None = None,
) -> tuple[ChunkingComparison, dict]:
    cfg = settings or get_settings()
    hb_cases = handbook_experiment_cases(cases)

    section_index = build_index_for_granularity(
        ChunkGranularity.section,
        settings=cfg,
        use_fake_embedder=use_fake_embedder,
    )
    subsection_index = build_index_for_granularity(
        ChunkGranularity.subsection,
        settings=cfg,
        use_fake_embedder=use_fake_embedder,
    )

    section_summary = run_retrieval_eval(
        hb_cases,
        granularity=ChunkGranularity.section,
        settings=cfg,
        index=section_index,
        use_fake_embedder=use_fake_embedder,
    )
    subsection_summary = run_retrieval_eval(
        hb_cases,
        granularity=ChunkGranularity.subsection,
        settings=cfg,
        index=subsection_index,
        use_fake_embedder=use_fake_embedder,
    )

    by_id_section = {r.case.question_id: r for r in section_summary.results}
    by_id_sub = {r.case.question_id: r for r in subsection_summary.results}

    section_only: list[int] = []
    subsection_only: list[int] = []
    for case in hb_cases:
        sid = case.question_id
        s = by_id_section[sid]
        u = by_id_sub[sid]
        if s.subsection_hit_at_5 and not u.subsection_hit_at_5:
            section_only.append(sid)
        if u.subsection_hit_at_5 and not s.subsection_hit_at_5:
            subsection_only.append(sid)

    comparison = ChunkingComparison(
        section_hit_at_5=section_summary.hit_rate,
        section_subsection_hit_at_5=section_summary.subsection_hit_rate,
        subsection_hit_at_5=subsection_summary.hit_rate,
        subsection_subsection_hit_at_5=subsection_summary.subsection_hit_rate,
        section_only_better=section_only,
        subsection_only_better=subsection_only,
    )
    details = {
        "section": section_summary,
        "subsection": subsection_summary,
        "cases": hb_cases,
    }
    return comparison, details