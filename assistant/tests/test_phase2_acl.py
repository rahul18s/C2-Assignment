"""Phase 2 — API key resolution, ACL, uniform not-found, list_sources."""

import pytest

from ska.access import (
    AuthenticationError,
    DocumentNotFoundError,
    filter_chunks_for_team,
    get_document_section,
    list_sources,
    resolve_team,
)
from ska.access.errors import NOT_FOUND_MESSAGE
from ska.config import get_settings
from ska.ingest.chunk_builder import build_corpus_chunks
from ska.ingest.models import ChunkGranularity


@pytest.fixture(autouse=True)
def clear_settings_cache():
    yield
    get_settings.cache_clear()


def test_resolve_team_assessment_keys():
    assert resolve_team("hr_key") == "hr"
    assert resolve_team("finance_key") == "finance"
    assert resolve_team("general_key") == "general"


def test_resolve_team_rejects_missing_invalid_revoked(monkeypatch):
    assert resolve_team("  hr_key  ") == "hr"

    with pytest.raises(AuthenticationError) as missing:
        resolve_team(None)
    assert missing.value.http_status == 401

    with pytest.raises(AuthenticationError):
        resolve_team("")
    with pytest.raises(AuthenticationError):
        resolve_team("not-a-real-key")

    monkeypatch.setenv("SKA_REVOKED_KEYS_JSON", '["hr_key"]')
    get_settings.cache_clear()
    with pytest.raises(AuthenticationError):
        resolve_team("hr_key")


def test_list_sources_counts_match_assessment(corpus_dir):
    general = list_sources("general", corpus_dir)
    finance = list_sources("finance", corpus_dir)
    hr = list_sources("hr", corpus_dir)

    assert len(general) == 5
    assert len(finance) == 8
    assert len(hr) == 8

    assert {s.team for s in general} == {"all"}
    assert {s.team for s in finance} == {"all", "finance"}
    assert {s.team for s in hr} == {"all", "hr"}

    hr_titles = {s.title for s in hr}
    assert "Salary Bands and Compensation" in hr_titles
    assert not any("Salary" in s.title for s in general)


def test_filter_chunks_drops_other_teams(corpus_dir):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    hr_only = [c for c in chunks if c.team == "hr"]
    assert hr_only

    general_view = filter_chunks_for_team("general", chunks)
    assert not any(c.team == "hr" for c in general_view)
    assert not any(c.team == "finance" for c in general_view)


def test_get_document_section_hr_can_read_band_structure(corpus_dir):
    section = get_document_section(
        "hr",
        "hr-salary-bands",
        "band-structure",
        corpus_dir=corpus_dir,
    )
    assert "Associate" in section.text
    assert section.section_id == "band-structure"


def test_get_document_section_acl_denial_matches_missing_doc(corpus_dir):
    with pytest.raises(DocumentNotFoundError) as forbidden:
        get_document_section(
            "finance",
            "hr-salary-bands",
            "band-structure",
            corpus_dir=corpus_dir,
        )
    with pytest.raises(DocumentNotFoundError) as missing:
        get_document_section(
            "finance",
            "no-such-document",
            "band-structure",
            corpus_dir=corpus_dir,
        )

    assert forbidden.value.http_status == 404
    assert missing.value.http_status == 404
    assert str(forbidden.value) == NOT_FOUND_MESSAGE
    assert str(missing.value) == str(forbidden.value)


def test_get_document_section_wrong_section_same_as_missing(corpus_dir):
    with pytest.raises(DocumentNotFoundError) as bad_section:
        get_document_section(
            "hr",
            "hr-salary-bands",
            "not-a-section",
            corpus_dir=corpus_dir,
        )
    assert str(bad_section.value) == NOT_FOUND_MESSAGE


@pytest.fixture
def corpus_dir():
    return get_settings().ska_corpus_dir