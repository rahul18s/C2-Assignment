"""Phase 0 verification — run with: pytest tests/test_phase0_setup.py -v"""

from pathlib import Path

import pytest

from ska.config import Settings, get_settings
from ska.corpus import (
    EXPECTED_DOC_COUNT,
    FORBIDDEN_CORPUS_NAMES,
    load_all_metadata,
    teams_visible_to_api_team,
)
from ska.paths import ANSWER_KEY_PATH, PROJECT_ROOT, SOURCE_SAMPLE_DOCS


def test_project_root_is_assistant_folder():
    assert PROJECT_ROOT.name == "assistant"
    assert (PROJECT_ROOT / "pyproject.toml").is_file()
    assert (PROJECT_ROOT / "data" / "corpus").is_dir()


def test_answer_key_not_in_corpus(settings: Settings):
    corpus_dir = settings.ska_corpus_dir
    for name in FORBIDDEN_CORPUS_NAMES:
        assert not (corpus_dir / name).exists()
    assert ANSWER_KEY_PATH.is_file(), "Assessment answer key should exist beside assistant/"


def test_corpus_has_twelve_documents(settings: Settings):
    files = sorted(settings.ska_corpus_dir.glob("*.md"))
    assert len(files) == EXPECTED_DOC_COUNT


def test_corpus_matches_assessment_sample_docs(settings: Settings):
    source = sorted(SOURCE_SAMPLE_DOCS.glob("*.md"))
    corpus = sorted(settings.ska_corpus_dir.glob("*.md"))
    assert len(source) == len(corpus)
    assert {p.name for p in source} == {p.name for p in corpus}


def test_all_documents_have_valid_front_matter(settings: Settings):
    docs = load_all_metadata(settings.ska_corpus_dir)
    assert len(docs) == EXPECTED_DOC_COUNT
    teams = {d.team for d in docs}
    assert teams == {"hr", "finance", "all"}


def test_leave_policy_versioning_metadata(settings: Settings):
    docs = load_all_metadata(settings.ska_corpus_dir)
    leave = [d for d in docs if d.doc_id == "hr-leave-policy"]
    assert len(leave) == 2
    versions = {d.version for d in leave}
    assert versions == {"1.0", "2.0"}
    statuses = {d.status for d in leave}
    assert "superseded by version 2.0" in statuses or any(
        s and "superseded" in s.lower() for s in statuses
    )


def test_api_key_team_mapping_defaults():
    settings = get_settings()
    mapping = settings.api_key_to_team
    assert mapping["hr_key"] == "hr"
    assert mapping["finance_key"] == "finance"
    assert mapping["general_key"] == "general"


def test_team_visibility_rules():
    assert teams_visible_to_api_team("hr") == frozenset({"hr", "all"})
    assert teams_visible_to_api_team("finance") == frozenset({"finance", "all"})
    assert teams_visible_to_api_team("general") == frozenset({"all"})


@pytest.fixture
def settings() -> Settings:
    return get_settings()


def test_corpus_dir_resolves_relative_to_project(settings: Settings):
    assert settings.ska_corpus_dir.is_absolute()
    assert settings.ska_corpus_dir == PROJECT_ROOT / "data" / "corpus"