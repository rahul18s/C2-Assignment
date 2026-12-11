#!/usr/bin/env python3
"""README + Docker deliverable checklist."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
COMPOSE = ROOT / "docker-compose.yml"
EVAL_REPORT = ROOT / "reports" / "evaluation.md"
CHUNKING_REPORT = ROOT / "reports" / "chunking_experiment.md"


def _fail(msg: str) -> int:
    print(f"FAIL: {msg}")
    return 1


def main() -> int:
    print("README + submission deliverables\n")

    if not README.is_file():
        return _fail(f"missing {README}")

    text = README.read_text(encoding="utf-8")
    checks: list[tuple[str, bool]] = [
        ("README has Mermaid architecture block", "```mermaid" in text and "flowchart" in text),
        ("README documents docker compose", "docker compose up" in text.lower()),
        ("README links evaluation reports", "reports/evaluation.md" in text),
        ("docker-compose.yml present", COMPOSE.is_file()),
        ("Evaluation report present", EVAL_REPORT.is_file()),
        ("Chunking experiment report present", CHUNKING_REPORT.is_file()),
    ]

    ok = True
    for label, passed in checks:
        status = "ok" if passed else "MISSING"
        print(f"  [{status}] {label}")
        ok = ok and passed

    print()
    if ok:
        print("PASSED: README + reports ready.")
        return 0
    return _fail("one or more deliverable checks failed")


if __name__ == "__main__":
    sys.exit(main())