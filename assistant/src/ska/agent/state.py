from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    api_key: str
    question: str
    query: str
    team: str
    hits: list[dict[str, Any]]
    query_rewritten: bool
    answer: str
    citations: list[dict[str, str]]
    refused: bool