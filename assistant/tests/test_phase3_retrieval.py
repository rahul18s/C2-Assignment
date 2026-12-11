"""Phase 3 — search_knowledge, rerank, KnowledgeService wiring."""

from pathlib import Path

import pytest

from ska.access import AuthenticationError, DocumentNotFoundError
from ska.config import get_settings
from ska.ingest.chunk_builder import build_corpus_chunks
from ska.ingest.models import ChunkGranularity
from ska.knowledge import KnowledgeService
from ska.retrieval.embeddings import DeterministicFakeEmbedder
from ska.retrieval.rerank import rerank_hits
from ska.retrieval.search import search_knowledge
from ska.retrieval.store import VectorIndex


@pytest.fixture
def corpus_dir() -> Path:
    return get_settings().ska_corpus_dir


@pytest.fixture
def section_index(tmp_path: Path, corpus_dir: Path) -> VectorIndex:
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    index = VectorIndex(tmp_path, ChunkGranularity.section, DeterministicFakeEmbedder())
    index.rebuild(chunks)
    return index


@pytest.fixture
def service(section_index: VectorIndex) -> KnowledgeService:
    return KnowledgeService(index=section_index)


@pytest.fixture(autouse=True)
def clear_settings_cache():
    yield
    get_settings.cache_clear()


def test_rerank_prefers_lexical_overlap():
    hits = [
        {
            "distance": 0.1,
            "document": "Annual Leave policy unrelated text",
            "metadata": {
                "doc_id": "a",
                "title": "A",
                "section_slug": "annual-leave",
                "section_title": "Annual Leave",
            },
        },
        {
            "distance": 0.15,
            "document": "Budget approval steps for managers",
            "metadata": {
                "doc_id": "b",
                "title": "B",
                "section_slug": "budget",
                "section_title": "Budget",
            },
        },
    ]
    ranked = rerank_hits("annual leave entitlement", hits, limit=2)
    assert ranked[0].doc_id == "a"


def test_search_knowledge_hr_sees_leave_not_general(section_index: VectorIndex, corpus_dir: Path):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    annual = next(
        c for c in chunks if c.doc_id == "hr-leave-policy" and c.section_title == "Annual Leave"
    )
    query = annual.embedding_input()

    hr_hits = search_knowledge("hr", query, section_index, limit=5)
    assert any(h.doc_id == "hr-leave-policy" for h in hr_hits)
    assert any("24" in h.snippet or "24 days" in h.snippet for h in hr_hits)

    general_hits = search_knowledge("general", query, section_index, limit=10)
    assert not any(h.doc_id == "hr-leave-policy" for h in general_hits)


def test_service_search_requires_valid_key(service: KnowledgeService):
    with pytest.raises(AuthenticationError):
        service.search_knowledge(None, "annual leave")


def test_service_a1_finance_search_no_hr_leaks(service: KnowledgeService, corpus_dir: Path):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    salary = next(c for c in chunks if c.doc_id == "hr-salary-bands")
    query = salary.embedding_input()

    hits = service.search_knowledge("finance_key", query, limit=10)
    for hit in hits:
        assert not hit.doc_id.startswith("hr-")


def test_service_list_sources_via_key(service: KnowledgeService):
    sources = service.list_sources("general_key")
    assert len(sources) == 5


def test_service_get_section_via_key(service: KnowledgeService):
    section = service.get_document_section("hr_key", "hr-salary-bands", "band-structure")
    assert section.section_id == "band-structure"


def test_service_get_section_acl_same_as_phase2(service: KnowledgeService):
    with pytest.raises(DocumentNotFoundError):
        service.get_document_section("finance_key", "hr-salary-bands", "band-structure")


def test_search_hit_fields_present(service: KnowledgeService, corpus_dir: Path):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    annual = next(c for c in chunks if c.doc_id == "hr-leave-policy")
    hits = service.search_knowledge("hr_key", annual.embedding_input(), limit=1)
    assert hits
    hit = hits[0]
    assert hit.doc_id
    assert hit.title
    assert hit.section_id
    assert hit.section_title
    assert hit.snippet
    assert 0.0 <= hit.score <= 1.0