#!/usr/bin/env python3
"""Phase 6 — FastAPI /ask smoke test (in-process TestClient)."""

from __future__ import annotations

import argparse
import sys

from fastapi.testclient import TestClient

from ska.access.errors import UNAUTHORIZED_MESSAGE
from ska.agent.llm import FakeChatClient, get_chat_client
from ska.api.app import AppResources, create_app
from ska.config import get_settings
from ska.knowledge import KnowledgeService


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fake-llm", action="store_true", help="Offline LLM (no OpenAI chat)")
    args = parser.parse_args()

    settings = get_settings()
    print("Phase 6 — FastAPI + Docker prep\n")

    try:
        service = KnowledgeService()
    except Exception as exc:  # noqa: BLE001
        print(f"Index error: {exc}")
        print("Build index: ska-index --fake-embeddings  (or ska-index with OPENAI_API_KEY)")
        return 1

    if args.fake_llm:
        llm = FakeChatClient()
        settings = settings.model_copy(update={"ska_use_fake_llm": True})
    else:
        if not settings.openai_api_key:
            print("OPENAI_API_KEY not set — use --fake-llm for offline smoke test.")
            return 1
        llm = get_chat_client()

    resources = AppResources(settings=settings, service=service, llm=llm)
    client = TestClient(create_app(resources=resources))

    health = client.get("/health")
    if health.status_code != 200:
        print(f"GET /health failed: {health.status_code}")
        return 1
    print("GET /health → ok")

    no_key = client.post("/ask", json={"question": "annual leave"})
    if no_key.status_code != 401 or no_key.json().get("detail") != UNAUTHORIZED_MESSAGE:
        print(f"POST /ask without key: expected 401 Unauthorized, got {no_key.status_code}")
        return 1
    print("POST /ask (no key) → 401 Unauthorized  [A5]")

    ask = client.post(
        "/ask",
        headers={"X-API-Key": "hr_key"},
        json={"question": "How many days of annual leave do employees get?"},
    )
    if ask.status_code != 200:
        print(f"POST /ask failed: {ask.status_code} {ask.text}")
        return 1

    body = ask.json()
    print(f"POST /ask (hr_key) → answer: {body['answer'][:80]!r}…")
    print(f"  citations: {body.get('citations')}")
    print(f"  refused: {body.get('refused')}")

    print("\nPASSED: HTTP API wiring looks good.")
    print("\nRun server locally:")
    print("  ska-api --host 0.0.0.0 --port 6565")
    print("\nDocker:")
    print("  docker compose up --build")
    print(
        "\nExample curl:\n"
        '  curl -s -X POST http://127.0.0.1:6565/ask \\\n'
        '    -H "X-API-Key: hr_key" -H "Content-Type: application/json" \\\n'
        '    -d \'{"question":"How many days of annual leave do employees get?"}\''
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())