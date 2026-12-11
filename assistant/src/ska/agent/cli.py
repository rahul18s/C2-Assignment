"""CLI: ska-ask --key hr_key "How many days of annual leave?" """

from __future__ import annotations

import argparse
import json
import sys

from ska.access.errors import AccessError
from ska.agent.graph import run_ask


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ask the Secure Knowledge Assistant agent")
    parser.add_argument("question", help="Employee question")
    parser.add_argument("--key", "--api-key", dest="api_key", required=True)
    parser.add_argument("--json", action="store_true", help="Print JSON response")
    args = parser.parse_args(argv)

    try:
        response = run_ask(args.api_key, args.question)
    except AccessError as exc:
        print(exc.message, file=sys.stderr)
        return exc.http_status if exc.http_status < 256 else 1

    if args.json:
        payload = {
            "answer": response.answer,
            "citations": response.citation_strings(),
            "refused": response.refused,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(response.answer)
    for cite in response.citation_strings():
        print(f"  - {cite}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())