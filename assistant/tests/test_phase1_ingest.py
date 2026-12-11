"""Phase 1 — chunking, versioning, index build, and filtered search."""

import os
from pathlib import Path

import pytest

from ska.config import get_settings
from ska.corpus import load_document_meta
from ska.ingest.chunk_builder import build_corpus_chunks
from ska.ingest.chunker import chunk_document_body, slugify_heading
from ska.ingest.models import ChunkGranularity
from ska.ingest.versioning import filter_indexable_documents, is_indexable
from ska.retrieval.embeddings import DeterministicFakeEmbedder
from ska.retrieval.store import VectorIndex


@pytest.fixture
def corpus_dir() -> Path:
    return get_settings().ska_corpus_dir


def test_slugify_heading_matches_api_section_ids():
    assert slugify_heading("Band Structure") == "band-structure"
    assert slugify_heading("5. Remote and Hybrid Working") == "remote-and-hybrid-working"


def test_superseded_leave_v1_is_not_indexable(corpus_dir: Path):
    v1 = load_document_meta(corpus_dir / "hr_leave_policy_v1.md")
    v2 = load_document_meta(corpus_dir / "hr_leave_policy_v2.md")
    assert not is_indexable(v1)
    assert is_indexable(v2)


def test_build_chunks_skip_superseded_document(corpus_dir: Path):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    doc_ids = {c.doc_id for c in chunks}
    assert "hr-leave-policy" in doc_ids
    leave_chunks = [c for c in chunks if c.doc_id == "hr-leave-policy"]
    annual = next(c for c in leave_chunks if "Annual Leave" in c.section_title)
    assert "24 days" in annual.text
    assert "20 days" not in annual.text


def test_salary_bands_chunked_into_four_sections(corpus_dir: Path):
    meta = load_document_meta(corpus_dir / "hr_salary_bands.md")
    import frontmatter

    body = frontmatter.load(meta.path).content
    chunks = chunk_document_body(meta, body, ChunkGranularity.section)
    assert len(chunks) == 4
    slugs = {c.section_slug for c in chunks}
    assert "band-structure" in slugs


def test_handbook_subsection_5_3_metadata(corpus_dir: Path):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.subsection)
    target = next(c for c in chunks if c.subsection_id == "5.3")
    assert "20 working days" in target.text.lower() or "20 working days" in target.text
    assert target.chapter_title is not None
    assert "Remote and Hybrid" in target.chapter_title


def test_indexable_document_count_is_eleven(corpus_dir: Path):
    from ska.corpus import load_all_metadata

    metas = load_all_metadata(corpus_dir)
    assert len(filter_indexable_documents(metas)) == 11


def test_fake_index_build_writes_manifest(tmp_path: Path, corpus_dir: Path):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    index = VectorIndex(tmp_path, ChunkGranularity.section, DeterministicFakeEmbedder())
    manifest = index.rebuild(chunks)

    assert manifest["document_count"] == 11
    assert manifest["chunk_count"] == len(chunks)
    assert manifest["chunk_count"] > 40
    assert (tmp_path / "manifest.json").is_file()
    assert index.collection.count() == len(chunks)


def test_search_respects_team_metadata_filter(tmp_path: Path, corpus_dir: Path):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    annual = next(
        c for c in chunks if c.doc_id == "hr-leave-policy" and c.section_title == "Annual Leave"
    )
    index = VectorIndex(tmp_path, ChunkGranularity.section, DeterministicFakeEmbedder())
    index.rebuild(chunks)

    # Fake embeddings are not semantic — use the chunk's own text so the query vector aligns.
    query = annual.embedding_input()
    hr_hits = index.search(query, api_team="hr", limit=3)
    assert any(h["metadata"]["doc_id"] == "hr-leave-policy" for h in hr_hits)

    general_hits = index.search(query, api_team="general", limit=10)
    assert not any(h["metadata"]["doc_id"] == "hr-leave-policy" for h in general_hits)


def _openai_configured() -> bool:
    get_settings.cache_clear()
    return bool(get_settings().openai_api_key or os.getenv("OPENAI_API_KEY"))


@pytest.mark.integration
@pytest.mark.skipif(not _openai_configured(), reason="OPENAI_API_KEY not set (.env or environment)")
def test_openai_index_build(tmp_path: Path, corpus_dir: Path):
    from ska.retrieval.embeddings import OpenAIEmbedder
    from ska.config import get_settings

    get_settings.cache_clear()
    settings = get_settings()
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    embedder = OpenAIEmbedder(settings.ska_embedding_model, settings.openai_api_key or "")
    index = VectorIndex(tmp_path, ChunkGranularity.section, embedder)
    manifest = index.rebuild(chunks)
    assert manifest["embedding_model"] == settings.ska_embedding_model