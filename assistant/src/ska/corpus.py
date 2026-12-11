"""Read-only helpers for the markdown corpus (Phase 0+)."""

from dataclasses import dataclass
from pathlib import Path

import frontmatter

from ska.config import Team

FORBIDDEN_CORPUS_NAMES = frozenset({"test_questions_all.md"})

EXPECTED_DOC_COUNT = 12
EXPECTED_TEAMS: frozenset[Team] = frozenset({"hr", "finance", "all"})


@dataclass(frozen=True)
class DocumentMeta:
    path: Path
    title: str
    doc_id: str
    team: Team | str
    date: str
    version: str
    status: str | None


def list_corpus_markdown_files(corpus_dir: Path) -> list[Path]:
    if not corpus_dir.is_dir():
        return []
    return sorted(corpus_dir.glob("*.md"))


def load_document_meta(path: Path) -> DocumentMeta:
    post = frontmatter.load(path)
    meta = post.metadata
    required = ("title", "doc_id", "team", "date", "version")
    missing = [k for k in required if k not in meta]
    if missing:
        raise ValueError(f"{path.name}: missing front matter fields: {missing}")
    return DocumentMeta(
        path=path,
        title=str(meta["title"]),
        doc_id=str(meta["doc_id"]),
        team=str(meta["team"]),
        date=str(meta["date"]),
        version=str(meta["version"]),
        status=str(meta["status"]) if meta.get("status") is not None else None,
    )


def load_all_metadata(corpus_dir: Path) -> list[DocumentMeta]:
    return [load_document_meta(p) for p in list_corpus_markdown_files(corpus_dir)]


def teams_visible_to_api_team(api_team: Team) -> frozenset[str]:
    """Which document team tags a caller may access (server-side ACL preview)."""
    if api_team == "hr":
        return frozenset({"hr", "all"})
    if api_team == "finance":
        return frozenset({"finance", "all"})
    return frozenset({"all"})