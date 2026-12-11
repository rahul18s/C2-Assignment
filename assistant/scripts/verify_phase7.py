#!/usr/bin/env python3
"""Phase 7 — evaluation and chunking experiment checklist."""

from __future__ import annotations

import sys

from ska.eval.answer_key import load_eval_cases
from ska.eval.cli import main as eval_main
from ska.paths import ANSWER_KEY_PATH


def main() -> int:
    print("Phase 7 — evaluation + chunking experiment\n")

    if not ANSWER_KEY_PATH.is_file():
        print(f"Missing answer key: {ANSWER_KEY_PATH}")
        return 1

    cases = load_eval_cases()
    print(f"Loaded {len(cases)} cases from answer key (35 answer + 9 refusal)")

    code = eval_main(["full", "--fake-embeddings", "--fake-llm"])
    if code != 0:
        return code

    print("\nPASSED: reports written under assistant/reports/")
    print("  - reports/evaluation.md")
    print("  - reports/chunking_experiment.md")
    print("\nRe-run with real index for submission numbers:")
    print("  ska-index && ska-eval full")
    return 0


if __name__ == "__main__":
    sys.exit(main())