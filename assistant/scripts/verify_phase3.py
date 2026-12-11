#!/usr/bin/env python3
"""Phase 3 checklist — KnowledgeService and search_knowledge."""

from __future__ import annotations

import argparse
import sys

from ska.config import get_settings
from ska.knowledge import KnowledgeService


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--query",
        default="annual leave entitlement",
        help="Live search query (needs OpenAI-built index at data/index)",
    )
    args = parser.parse_args()

    settings = get_settings()
    print("Phase 3 — retrieval & knowledge tools\n")

    try:
        service = KnowledgeService()
    except Exception as exc:  # noqa: BLE001 — user-facing verify script
        print(f"Cannot open index: {exc}")
        print("Build index first: ska-index  (or verify_phase1.py --build --fake-embeddings)")
        return 1

    print("list_sources (general_key):", len(service.list_sources("general_key")))
    print("list_sources (hr_key):", len(service.list_sources("hr_key")))

    if not settings.openai_api_key:
        print("\nOPENAI_API_KEY not set — skipping live semantic search.")
        print("PASSED: service wiring OK (run full search after ska-index + .env).")
        return 0

    print(f"\nsearch_knowledge hr_key — {args.query!r}")
    hr_hits = service.search_knowledge("hr_key", args.query, limit=3)
    for idx, hit in enumerate(hr_hits, start=1):
        print(f"  {idx}. {hit.title} / {hit.section_title} (score={hit.score})")

    gen_hits = service.search_knowledge("general_key", args.query, limit=5)
    hr_leaked = any(h.doc_id == "hr-leave-policy" for h in gen_hits)
    print(f"\ngeneral_key same query — hits={len(gen_hits)}, hr leave leaked={hr_leaked}")

    if hr_hits and hr_leaked:
        print("\nFAILED: general_key should not see hr-leave-policy in search hits.")
        return 1

    print("\nPASSED: Phase 3 retrieval looks good.")
    print(
        "\nRun: pytest tests/test_phase0_setup.py tests/test_phase1_ingest.py "
        "tests/test_phase2_acl.py tests/test_phase3_retrieval.py -v -m 'not integration'"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())