#!/usr/bin/env python3
"""Phase 2 checklist — API keys, list_sources, get_document_section ACL."""

from __future__ import annotations

import sys

from ska.access import (
    AuthenticationError,
    DocumentNotFoundError,
    get_document_section,
    list_sources,
    resolve_team,
)
from ska.access.errors import NOT_FOUND_MESSAGE
from ska.config import get_settings


def main() -> int:
    settings = get_settings()
    corpus_dir = settings.ska_corpus_dir

    print("Phase 2 — API key ACL\n")

    for key in ("hr_key", "finance_key", "general_key"):
        team = resolve_team(key)
        sources = list_sources(team, corpus_dir)
        print(f"{key} → {team}: {len(sources)} sources")

    print("\nget_document_section (hr_key, hr-salary-bands, band-structure):")
    section = get_document_section(
        "hr", "hr-salary-bands", "band-structure", corpus_dir=corpus_dir
    )
    print(f"  OK — {section.section_title!r}, {len(section.text)} chars")

    print("\nfinance_key forbidden vs fake doc (A2 message parity):")
    messages: list[str] = []
    for doc_id in ("hr-salary-bands", "totally-fake-doc-id"):
        try:
            get_document_section(
                "finance", doc_id, "band-structure", corpus_dir=corpus_dir
            )
        except DocumentNotFoundError as exc:
            messages.append(str(exc))
    same = messages[0] == messages[1] == NOT_FOUND_MESSAGE
    print(f"  same message: {same} ({messages[0]!r})")

    print("\nAuth failures (A5/A6 preview):")
    try:
        resolve_team(None)
    except AuthenticationError:
        print("  missing key → 401")

    errors: list[str] = []
    if not same:
        errors.append("A2: forbidden and missing doc should share NOT_FOUND_MESSAGE")

    print()
    if errors:
        print("FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("PASSED: Phase 2 ACL looks good.")
    print("\nRun: pytest tests/test_phase0_setup.py tests/test_phase1_ingest.py tests/test_phase2_acl.py -v -m 'not integration'")
    return 0


if __name__ == "__main__":
    sys.exit(main())