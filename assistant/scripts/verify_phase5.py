#!/usr/bin/env python3
"""Phase 5 — agent graph smoke test."""

from __future__ import annotations

import argparse
import sys

from ska.agent.graph import run_ask
from ska.agent.llm import FakeChatClient, get_chat_client
from ska.config import get_settings
from ska.knowledge import KnowledgeService


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--key", default="hr_key")
    parser.add_argument("--question", default="How many days of annual leave do employees get?")
    parser.add_argument("--fake-llm", action="store_true", help="Offline LLM (no OpenAI chat call)")
    args = parser.parse_args()

    settings = get_settings()
    print("Phase 5 — LangGraph agent\n")

    try:
        service = KnowledgeService()
    except Exception as exc:  # noqa: BLE001
        print(f"Index error: {exc}")
        return 1

    if args.fake_llm:
        llm = FakeChatClient()
    else:
        if not settings.openai_api_key:
            print("OPENAI_API_KEY not set — use --fake-llm for offline smoke test.")
            return 1
        llm = get_chat_client()

    try:
        response = run_ask(args.key, args.question, service=service, llm=llm)
    except Exception as exc:  # noqa: BLE001
        print(f"Ask failed: {exc}")
        return 1

    print(f"Question: {args.question!r}")
    print(f"Answer:   {response.answer!r}")
    print(f"Refused:  {response.refused}")
    for cite in response.citation_strings():
        print(f"  cite: {cite}")

    if not args.fake_llm and "annual leave" in args.question.lower():
        if response.refused or "24" not in response.answer:
            print("\nNote: expected 24 days for Q1 — tune SKA_RELEVANCE_THRESHOLD or re-index.")

    print("\nPASSED: agent run completed.")
    print("Audit log:", settings.ska_audit_log_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())