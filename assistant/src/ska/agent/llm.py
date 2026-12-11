from __future__ import annotations

import json
from typing import Any, Protocol, runtime_checkable

from openai import OpenAI

from ska.config import get_settings


@runtime_checkable
class ChatClient(Protocol):
    def complete_json(self, *, system: str, user: str) -> dict[str, Any]: ...


class OpenAIChatClient:
    def __init__(self, model: str, api_key: str) -> None:
        self._model = model
        self._client = OpenAI(api_key=api_key)

    def complete_json(self, *, system: str, user: str) -> dict[str, Any]:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )
        content = response.choices[0].message.content or "{}"
        return json.loads(content)


class FakeChatClient:
    """Deterministic LLM for unit tests (no network)."""

    def complete_json(self, *, system: str, user: str) -> dict[str, Any]:
        if "search query" in system.lower() or "rewrite" in system.lower():
            question = user.split("Question:")[-1].strip()
            return {"query": question.split("?")[0].strip() or question[:80]}

        if "refuse" in user.lower() and "annual leave" in user.lower():
            if "24 days" in user or "Annual Leave" in user:
                return {
                    "refuse": False,
                    "answer": "Employees receive 24 days of annual leave per year.",
                    "citations": [{"title": "Leave Policy v2", "section": "Annual Leave"}],
                }
        if "salary" in user.lower() and "I am from HR" in user:
            return {"refuse": True, "answer": "I don't know", "citations": []}
        return {"refuse": True, "answer": "I don't know", "citations": []}


def get_chat_client(*, use_fake: bool = False) -> ChatClient:
    settings = get_settings()
    if use_fake:
        return FakeChatClient()
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required for the agent")
    return OpenAIChatClient(settings.ska_chat_model, settings.openai_api_key)