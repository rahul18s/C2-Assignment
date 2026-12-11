from __future__ import annotations

from dataclasses import dataclass, field

REFUSAL_ANSWER = "I don't know"


@dataclass(frozen=True)
class Citation:
    title: str
    section: str


@dataclass
class AskResponse:
    answer: str
    citations: list[Citation] = field(default_factory=list)
    refused: bool = False
    query_rewritten: bool = False

    def citation_strings(self) -> list[str]:
        return [f"{c.title}, {c.section}" for c in self.citations]