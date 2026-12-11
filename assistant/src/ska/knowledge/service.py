from __future__ import annotations

from ska.access.keys import resolve_team
from ska.access.sections import DocumentSection, get_document_section
from ska.access.sources import SourceRecord, list_sources as list_sources_for_team
from ska.config import Settings, get_settings
from ska.knowledge.models import SearchHit
from ska.retrieval.index_factory import open_vector_index
from ska.retrieval.search import search_knowledge as search_knowledge_for_team
from ska.retrieval.store import VectorIndex


class KnowledgeService:
    """Three assessment tools behind API-key auth (MCP / HTTP in later phases)."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        index: VectorIndex | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._index_override = index

    def _vector_index(self) -> VectorIndex:
        if self._index_override is not None:
            return self._index_override
        return open_vector_index(self.settings)

    def search_knowledge(
        self,
        api_key: str | None,
        query: str,
        *,
        limit: int = 5,
    ) -> list[SearchHit]:
        team = resolve_team(api_key, settings=self.settings)
        return search_knowledge_for_team(
            team,
            query,
            self._vector_index(),
            limit=limit,
        )

    def list_sources(self, api_key: str | None) -> list[SourceRecord]:
        team = resolve_team(api_key, settings=self.settings)
        return list_sources_for_team(team, self.settings.ska_corpus_dir)

    def get_document_section(
        self,
        api_key: str | None,
        doc_id: str,
        section_id: str,
    ) -> DocumentSection:
        team = resolve_team(api_key, settings=self.settings)
        return get_document_section(
            team,
            doc_id,
            section_id,
            corpus_dir=self.settings.ska_corpus_dir,
        )