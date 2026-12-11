"""list_sources — documents visible to the caller (no vector search)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ska.access.policy import list_allowed_documents
from ska.config import Team


@dataclass(frozen=True)
class SourceRecord:
    doc_id: str
    title: str
    team: str
    date: str
    version: str


def list_sources(api_team: Team, corpus_dir: Path) -> list[SourceRecord]:
    return [
        SourceRecord(
            doc_id=m.doc_id,
            title=m.title,
            team=str(m.team),
            date=m.date,
            version=m.version,
        )
        for m in list_allowed_documents(api_team, corpus_dir)
    ]