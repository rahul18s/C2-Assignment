"""Document visibility and chunk filtering by API team."""

from __future__ import annotations

from pathlib import Path

from ska.config import Team
from ska.corpus import DocumentMeta, load_all_metadata, teams_visible_to_api_team
from ska.ingest.models import Chunk
from ska.ingest.versioning import filter_indexable_documents


def document_team_visible_to_api_team(api_team: Team, doc_team: str) -> bool:
    return doc_team in teams_visible_to_api_team(api_team)


def filter_chunks_for_team(api_team: Team, chunks: list[Chunk]) -> list[Chunk]:
    allowed = teams_visible_to_api_team(api_team)
    return [c for c in chunks if c.team in allowed]


def list_allowed_documents(api_team: Team, corpus_dir: Path) -> list[DocumentMeta]:
    """Indexable corpus files this API team may read (metadata only)."""
    visible = teams_visible_to_api_team(api_team)
    metas = filter_indexable_documents(load_all_metadata(corpus_dir))
    allowed = [m for m in metas if m.team in visible]
    return sorted(allowed, key=lambda m: (m.title.lower(), m.doc_id))