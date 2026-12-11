#!/usr/bin/env python3
"""Human-friendly Phase 0 checklist (runs without pytest)."""

from __future__ import annotations

import sys
from collections import Counter

from ska.config import get_settings
from ska.corpus import load_all_metadata, teams_visible_to_api_team
from ska.paths import ANSWER_KEY_PATH, PROJECT_ROOT


def main() -> int:
    settings = get_settings()
    print("Secure Knowledge Assistant — Phase 0 verify\n")
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Corpus dir:   {settings.ska_corpus_dir}")
    print(f"Answer key:   {ANSWER_KEY_PATH} (not indexed)\n")

    errors: list[str] = []

    if not settings.ska_corpus_dir.is_dir():
        errors.append("Corpus directory missing")
    else:
        md_files = list(settings.ska_corpus_dir.glob("*.md"))
        print(f"Markdown files in corpus: {len(md_files)}")
        if len(md_files) != 12:
            errors.append(f"Expected 12 corpus files, found {len(md_files)}")

        if (settings.ska_corpus_dir / "test_questions_all.md").exists():
            errors.append("Answer key must not be in data/corpus")

    try:
        docs = load_all_metadata(settings.ska_corpus_dir)
        by_team = Counter(d.team for d in docs)
        print("\nDocuments by team tag:")
        for team, count in sorted(by_team.items()):
            print(f"  {team}: {count}")
    except Exception as exc:  # noqa: BLE001 — diagnostic script
        errors.append(f"Front matter parse error: {exc}")
        docs = []

    print("\nAPI key → team (assessment keys):")
    for key, team in sorted(settings.api_key_to_team.items()):
        visible = ", ".join(sorted(teams_visible_to_api_team(team)))
        print(f"  {key} → {team}  (may access doc teams: {visible})")

    print()
    if errors:
        print("FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("PASSED: Phase 0 scaffold looks good.")
    print("\nNext: pytest tests/test_phase0_setup.py -v")
    return 0


if __name__ == "__main__":
    sys.exit(main())