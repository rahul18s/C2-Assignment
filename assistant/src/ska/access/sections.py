"""get_document_section — full section text with ACL enforced in code."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import frontmatter

from ska.access.errors import DocumentNotFoundError, NOT_FOUND_MESSAGE
from ska.access.policy import list_allowed_documents
from ska.config import Team
from ska.corpus import DocumentMeta
from ska.ingest.chunker import chunk_document_body
from ska.ingest.models import Chunk, ChunkGranularity


@dataclass(frozen=True)
class DocumentSection:
    doc_id: str
    title: str
    section_id: str
    section_title: str
    text: str
    team: str
    date: str
    version: str
    subsection_id: str | None = None
    chapter_title: str | None = None


def get_document_section(
    api_team: Team,
    doc_id: str,
    section_id: str,
    *,
    corpus_dir: Path,
) -> DocumentSection:
    """Return section content or raise DocumentNotFoundError (ACL deny == missing)."""
    doc_id = doc_id.strip()
    section_id = section_id.strip()
    if not doc_id or not section_id:
        raise DocumentNotFoundError(NOT_FOUND_MESSAGE)

    allowed_ids = {m.doc_id for m in list_allowed_documents(api_team, corpus_dir)}
    if doc_id not in allowed_ids:
        raise DocumentNotFoundError(NOT_FOUND_MESSAGE)

    meta = _indexable_meta_for_doc_id(corpus_dir, doc_id)
    if meta is None:
        raise DocumentNotFoundError(NOT_FOUND_MESSAGE)

    chunk = _find_chunk(meta, section_id)
    if chunk is None:
        raise DocumentNotFoundError(NOT_FOUND_MESSAGE)

    return DocumentSection(
        doc_id=chunk.doc_id,
        title=chunk.title,
        section_id=chunk.section_slug,
        section_title=chunk.section_title,
        text=chunk.text,
        team=chunk.team,
        date=chunk.date,
        version=chunk.version,
        subsection_id=chunk.subsection_id,
        chapter_title=chunk.chapter_title,
    )

def _indexable_meta_for_doc_id(corpus_dir: Path, doc_id: str) -> DocumentMeta | None:
    from ska.corpus import load_all_metadata
    from ska.ingest.versioning import filter_indexable_documents

    for meta in filter_indexable_documents(load_all_metadata(corpus_dir)):
        if meta.doc_id == doc_id:
            return meta
    return None


def _find_chunk(meta: DocumentMeta, section_id: str) -> Chunk | None:
    body = frontmatter.load(meta.path).content
    for granularity in (ChunkGranularity.section, ChunkGranularity.subsection):
        for chunk in chunk_document_body(meta, body, granularity):
            if chunk.section_slug == section_id:
                return chunk
    return None