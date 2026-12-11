from __future__ import annotations

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, description="Employee question")
    api_key: str | None = Field(
        default=None,
        description="Assessment key (hr_key, finance_key, general_key); prefer X-API-Key header",
    )


class AskResponseBody(BaseModel):
    answer: str
    citations: list[str]
    refused: bool
    query_rewritten: bool = False