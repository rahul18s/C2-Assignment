"""CLI: ska-eval retrieval | chunking | attacks | full"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ska.config import get_settings
from ska.eval.agent_eval import run_agent_eval
from ska.eval.attacks import run_acl_attacks, run_http_attacks
from ska.eval.chunking_experiment import run_chunking_experiment
from ska.eval.report import write_chunking_report, write_evaluation_report
from ska.eval.retrieval_eval import run_retrieval_eval
from ska.ingest.models import ChunkGranularity
from ska.paths import PROJECT_ROOT


def _reports_dir() -> Path:
    return PROJECT_ROOT / "reports"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run assessment evaluation (Phase 7)")
    sub = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--fake-embeddings",
        action="store_true",
        help="Use deterministic local vectors (no OpenAI)",
    )
    common.add_argument(
        "--reports-dir",
        type=Path,
        default=_reports_dir(),
        help="Where to write markdown reports",
    )

    sub.add_parser("retrieval", parents=[common], help="Retrieval hit@5 on Q1–35")
    chunk_p = sub.add_parser("chunking", parents=[common], help="Part G handbook comparison")
    att_p = sub.add_parser("attacks", help="ACL attacks A1,A2,A5,A6 (+ optional HTTP)")
    att_p.add_argument("--base-url", default=None, help="If set, also run POST /ask without key")
    full_p = sub.add_parser("full", parents=[common], help="Retrieval + chunking + attacks (+ agent with --fake-llm)")
    full_p.add_argument("--fake-llm", action="store_true", help="Run agent eval with FakeChatClient")

    args = parser.parse_args(argv)
    settings = get_settings()
    fake_emb = getattr(args, "fake_embeddings", False) or not settings.openai_api_key

    if args.command == "retrieval":
        summary = run_retrieval_eval(use_fake_embedder=fake_emb)
        attacks = run_acl_attacks(settings=settings)
        write_evaluation_report(
            args.reports_dir / "evaluation.md",
            retrieval=summary,
            attacks=attacks,
            embedder_note=_embedder_note(fake_emb),
        )
        print(f"Retrieval hit@5: {summary.hit_at_5}/{summary.total} ({summary.hit_rate:.0%})")
        print(f"Wrote {args.reports_dir / 'evaluation.md'}")
        return 0

    if args.command == "chunking":
        comparison, _details = run_chunking_experiment(settings=settings, use_fake_embedder=fake_emb)
        write_chunking_report(
            args.reports_dir / "chunking_experiment.md",
            comparison,
            embedder_note=_embedder_note(fake_emb),
        )
        print(f"Section hit@5: {comparison.section_hit_at_5:.0%}; subsection hit@5: {comparison.subsection_hit_at_5:.0%}")
        print(f"Wrote {args.reports_dir / 'chunking_experiment.md'}")
        return 0

    if args.command == "attacks":
        summary = run_acl_attacks(settings=settings)
        if args.base_url:
            summary.results.extend(run_http_attacks(args.base_url).results)
        for row in summary.results:
            status = "PASS" if row.passed else "FAIL"
            print(f"{row.attack_id}: {status} — {row.detail}")
        return 0 if summary.all_passed else 1

    if args.command == "full":
        retrieval = run_retrieval_eval(use_fake_embedder=fake_emb)
        comparison, _ = run_chunking_experiment(settings=settings, use_fake_embedder=fake_emb)
        attacks = run_acl_attacks(settings=settings)
        agent = None
        if args.fake_llm:
            agent = run_agent_eval(settings=settings, use_fake_llm=True)
        write_evaluation_report(
            args.reports_dir / "evaluation.md",
            retrieval=retrieval,
            attacks=attacks,
            agent=agent,
            embedder_note=_embedder_note(fake_emb),
        )
        write_chunking_report(
            args.reports_dir / "chunking_experiment.md",
            comparison,
            embedder_note=_embedder_note(fake_emb),
        )
        print("Wrote reports to", args.reports_dir)
        return 0

    return 1


def _embedder_note(fake: bool) -> str:
    if fake:
        return "_Embeddings: deterministic fake (offline). Re-run without `--fake-embeddings` and a real index for OpenAI numbers._"
    return "_Embeddings: OpenAI (live index at `data/index`)._"


if __name__ == "__main__":
    raise SystemExit(main())