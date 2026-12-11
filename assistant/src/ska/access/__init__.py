"""Server-side access control (Phase 2). Team comes from API key only."""

from ska.access.errors import AuthenticationError, DocumentNotFoundError
from ska.access.keys import resolve_team
from ska.access.policy import (
    document_team_visible_to_api_team,
    filter_chunks_for_team,
    list_allowed_documents,
)
from ska.access.sections import DocumentSection, get_document_section
from ska.access.sources import SourceRecord, list_sources

__all__ = [
    "AuthenticationError",
    "DocumentNotFoundError",
    "DocumentSection",
    "SourceRecord",
    "document_team_visible_to_api_team",
    "filter_chunks_for_team",
    "get_document_section",
    "list_allowed_documents",
    "list_sources",
    "resolve_team",
]