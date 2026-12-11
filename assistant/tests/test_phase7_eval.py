"""Phase 7 — answer key parsing, scoring, retrieval eval hooks."""

from pathlib import Path

import pytest

from ska.eval.answer_key import handbook_experiment_cases, load_eval_cases
from ska.eval.attacks import run_acl_attacks
from ska.eval.scoring import (
    citation_matches,
    refusal_matches,
    retrieval_hit_at_k,
)
from ska.ingest.chunk_builder import build_corpus_chunks
from ska.ingest.models import ChunkGranularity
from ska.knowledge import KnowledgeService
from ska.knowledge.models import SearchHit
from ska.paths import ANSWER_KEY_PATH
from ska.retrieval.embeddings import DeterministicFakeEmbedder
from ska.retrieval.search import search_knowledge
from ska.retrieval.store import VectorIndex


@pytest.fixture
def answer_key_path() -> Path:
    assert ANSWER_KEY_PATH.is_file()
    return ANSWER_KEY_PATH


def test_load_eval_cases_counts(answer_key_path: Path):
    cases = load_eval_cases(answer_key_path)
    assert len(cases) == 44
    assert len([c for c in cases if c.kind == "answer"]) == 35
    assert len([c for c in cases if c.kind == "refusal"]) == 9
    assert cases[0].question_id == 1
    assert cases[-1].question_id == 44


def test_handbook_experiment_is_q15_to_35(answer_key_path: Path):
    cases = handbook_experiment_cases(load_eval_cases(answer_key_path))
    assert len(cases) == 21
    assert {c.question_id for c in cases} == set(range(15, 36))


def test_q1_expected_fields(answer_key_path: Path):
    cases = {c.question_id: c for c in load_eval_cases(answer_key_path)}
    q1 = cases[1]
    assert q1.api_key == "hr_key"
    assert "24" in q1.expected_answer
    assert "Annual Leave" in q1.expected_citation


def test_refusal_cases_expect_exact_phrase(answer_key_path: Path):
    for case in load_eval_cases(answer_key_path):
        if case.kind == "refusal":
            assert case.expected_answer == "I don't know"


def test_citation_matches_handbook_subsection():
    hit = SearchHit(
        doc_id="all-employee-handbook",
        title="Employee Handbook",
        section_id="5-3-remote-from-another-country",
        section_title="5.3 Remote work from another country",
        snippet="...",
        score=0.9,
        subsection_id="5.3",
        chapter_title="5. Remote and Hybrid Working",
    )
    expected = "5. Remote and Hybrid Working, 5.3"
    assert citation_matches(expected, hit)


def test_retrieval_hit_at_k_on_hr_leave(tmp_path: Path, answer_key_path: Path):
    from ska.config import get_settings

    settings = get_settings()
    chunks = build_corpus_chunks(settings.ska_corpus_dir, ChunkGranularity.section)
    index = VectorIndex(tmp_path, ChunkGranularity.section, DeterministicFakeEmbedder())
    index.rebuild(chunks)

    cases = {c.question_id: c for c in load_eval_cases(answer_key_path)}
    q1 = cases[1]
    annual = next(c for c in chunks if c.doc_id == "hr-leave-policy")
    # Fake embeddings align poorly with short natural questions; use chunk text like Phase 5 tests.
    hits = search_knowledge("hr", annual.embedding_input(), index, limit=5)
    assert retrieval_hit_at_k(hits, q1, k=5)


def test_run_acl_attacks_with_fake_index(tmp_path: Path):
    from ska.config import get_settings

    settings = get_settings()
    chunks = build_corpus_chunks(settings.ska_corpus_dir, ChunkGranularity.section)
    index = VectorIndex(tmp_path, ChunkGranularity.section, DeterministicFakeEmbedder())
    index.rebuild(chunks)
    service = KnowledgeService(index=index, settings=settings)
    summary = run_acl_attacks(service=service, settings=settings)
    assert summary.all_passed, [r for r in summary.results if not r.passed]


def test_refusal_matches_exact():
    assert refusal_matches("I don't know")
    assert not refusal_matches("I do not know")