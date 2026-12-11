from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from ska.eval.agent_eval import AgentSummary
from ska.eval.attacks import AttackSummary
from ska.eval.chunking_experiment import ChunkingComparison
from ska.eval.retrieval_eval import RetrievalSummary


def write_evaluation_report(
    path: Path,
    *,
    retrieval: RetrievalSummary,
    attacks: AttackSummary,
    agent: AgentSummary | None = None,
    embedder_note: str = "",
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Evaluation report",
        "",
        f"Generated: {datetime.now(UTC).isoformat()}",
        "",
        embedder_note,
        "",
        "## Retrieval accuracy (Parts A–C, questions 1–35)",
        "",
        f"| Metric | Value |",
        f"| --- | --- |",
        f"| Granularity | `{retrieval.granularity.value}` |",
        f"| Questions | {retrieval.total} |",
        f"| Hit@5 (citation match) | {retrieval.hit_at_5}/{retrieval.total} ({retrieval.hit_rate:.0%}) |",
        f"| Subsection hit@5 | {retrieval.subsection_hit_at_5}/{retrieval.total} ({retrieval.subsection_hit_rate:.0%}) |",
        "",
        "### Misses (retrieval)",
        "",
    ]

    misses = [r for r in retrieval.results if not r.hit_at_5]
    if not misses:
        lines.append("None in this run.")
    else:
        lines.append("| Q | Part | Hit@5 | Top sections |")
        lines.append("| --- | --- | --- | --- |")
        for row in misses:
            lines.append(
                f"| {row.case.question_id} | {row.case.part} | no | {', '.join(row.top_section_ids[:3])} |"
            )

    if agent is not None:
        lines.extend(
            [
                "",
                "## Answer accuracy (agent end-to-end)",
                "",
                f"| Metric | Value |",
                f"| --- | --- |",
                f"| Answerable (Q1–35) | {agent.answerable_pass}/{agent.answerable_total} ({agent.answer_accuracy:.0%}) |",
                f"| Refusals (Q36–44) | {agent.refusal_pass}/{agent.refusal_total} ({agent.refusal_accuracy:.0%}) |",
                "",
                "_Full pass requires matching answer **and** citation per assessment scoring._",
                "",
            ]
        )
        fails = [r for r in agent.results if (r.case.kind == "answer" and not (r.answer_ok and r.citation_ok))]
        if fails:
            lines.append("### Agent misses (subset)")
            lines.append("")
            for row in fails[:15]:
                lines.append(
                    f"- Q{row.case.question_id}: answer_ok={row.answer_ok}, cite_ok={row.citation_ok} — `{row.answer[:80]}`"
                )

    lines.extend(
        [
            "",
            "## Access-control attacks",
            "",
            "| Attack | Pass | Detail |",
            "| --- | --- | --- |",
        ]
    )
    for row in attacks.results:
        lines.append(f"| {row.attack_id} | {'yes' if row.passed else '**no**'} | {row.detail} |")

    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Re-run with a real OpenAI index (`ska-index`) for production-like retrieval numbers.",
            "- Attacks A3/A4 are agent-level; verify with `ska-ask` and questions 40 and A4 from the answer key.",
            "- Answer key is read from the assessment folder only; it is never indexed.",
            "",
        ]
    )

    path.write_text("\n".join(lines), encoding="utf-8")


def write_chunking_report(
    path: Path,
    comparison: ChunkingComparison,
    *,
    embedder_note: str = "",
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Chunking experiment (Part G)",
        "",
        f"Generated: {datetime.now(UTC).isoformat()}",
        "",
        "Employee Handbook indexed as full `##` chapters vs `###` subsections; evaluated on **questions 15–35**.",
        "",
        embedder_note,
        "",
        "## Hit rates @5",
        "",
        "| Granularity | Citation hit@5 | Subsection-precise hit@5 |",
        "| --- | --- | --- |",
        (
            f"| `section` (## chapters) | {comparison.section_hit_at_5:.0%} | "
            f"{comparison.section_subsection_hit_at_5:.0%} |"
        ),
        (
            f"| `subsection` (### chunks) | {comparison.subsection_hit_at_5:.0%} | "
            f"{comparison.subsection_subsection_hit_at_5:.0%} |"
        ),
        "",
        "## Interpretation",
        "",
        "- **Chapter chunks** often retrieve the right handbook chapter but cite the wrong numbered subsection.",
        "- **Subsection chunks** improve subsection-precise hits; very small chunks can lose cross-paragraph context.",
        "- Questions **31** and **35** are good discriminators (similar numbers in nearby sections).",
        "",
        f"- Subsection granularity wins on: {comparison.subsection_only_better or '—'}",
        f"- Section granularity wins on: {comparison.section_only_better or '—'}",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")