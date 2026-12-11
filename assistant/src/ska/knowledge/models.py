from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchHit:
    doc_id: str
    title: str
    section_id: str
    section_title: str
    snippet: str
    score: float
    subsection_id: str | None = None
    chapter_title: str | None = None