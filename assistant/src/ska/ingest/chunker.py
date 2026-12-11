import re
from typing import Iterable

import frontmatter

from ska.corpus import DocumentMeta
from ska.ingest.models import Chunk, ChunkGranularity

_SUBSECTION_HEADING = re.compile(r"^###\s+(?P<heading>.+)$", re.MULTILINE)
_SECTION_HEADING = re.compile(r"^##\s+(?P<heading>.+)$", re.MULTILINE)
_SUBSECTION_ID = re.compile(r"^(\d+\.\d+)\b")


def slugify_heading(heading: str) -> str:
    """Stable section id for get_document_section (e.g. 'Band Structure' -> 'band-structure')."""
    text = heading.strip()
    text = re.sub(r"^\d+\.\s*", "", text)
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "section"


def parse_subsection_id(heading: str) -> str | None:
    match = _SUBSECTION_ID.match(heading.strip())
    return match.group(1) if match else None


def _split_by_pattern(body: str, pattern: re.Pattern[str]) -> list[tuple[str, str]]:
    """Return (heading, content) pairs; content includes the heading line."""
    matches = list(pattern.finditer(body))
    if not matches:
        return []
    parts: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        heading = match.group("heading").strip()
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        chunk_text = body[start:end].strip()
        parts.append((heading, chunk_text))
    return parts


def chunk_document_body(
    meta: DocumentMeta,
    body: str,
    granularity: ChunkGranularity,
) -> list[Chunk]:
    body = body.strip()
    if not body:
        return []

    if granularity == ChunkGranularity.subsection:
        subsections = _split_by_pattern(body, _SUBSECTION_HEADING)
        if subsections:
            return _chunks_from_parts(meta, subsections, use_chapter_context=True)
        sections = _split_by_pattern(body, _SECTION_HEADING)
        return _chunks_from_parts(meta, sections, use_chapter_context=False)

    sections = _split_by_pattern(body, _SECTION_HEADING)
    return _chunks_from_parts(meta, sections, use_chapter_context=False)


def _chunks_from_parts(
    meta: DocumentMeta,
    parts: Iterable[tuple[str, str]],
    *,
    use_chapter_context: bool,
) -> list[Chunk]:
    chunks: list[Chunk] = []

    for heading, text in parts:
        subsection_id = parse_subsection_id(heading) if use_chapter_context else None
        chapter_title = None

        section_slug = slugify_heading(heading)
        if subsection_id:
            section_slug = f"{subsection_id.replace('.', '-')}-{section_slug}"

        chunk_id = f"{meta.doc_id}:{section_slug}"
        chunks.append(
            Chunk(
                chunk_id=chunk_id,
                doc_id=meta.doc_id,
                title=meta.title,
                team=str(meta.team),
                date=meta.date,
                version=meta.version,
                section_title=heading,
                section_slug=section_slug,
                subsection_id=subsection_id,
                chapter_title=chapter_title,
                text=text,
                source_file=meta.path.name,
            )
        )

    if use_chapter_context:
        chunks = _attach_chapter_titles(chunks, meta)

    return chunks


def _attach_chapter_titles(chunks: list[Chunk], meta: DocumentMeta) -> list[Chunk]:
    """Set chapter_title from the handbook ## section that contains each ### chunk."""
    body = frontmatter.load(meta.path).content

    section_starts: list[tuple[int, str]] = []
    for match in _SECTION_HEADING.finditer(body):
        section_starts.append((match.start(), match.group("heading").strip()))

    updated: list[Chunk] = []
    for chunk in chunks:
        if not chunk.subsection_id:
            updated.append(chunk)
            continue
        pos = body.find(chunk.text[: min(80, len(chunk.text))])
        chapter: str | None = None
        if pos >= 0:
            for start, title in section_starts:
                if start <= pos:
                    chapter = title
                else:
                    break
        updated.append(
            Chunk(
                chunk_id=chunk.chunk_id,
                doc_id=chunk.doc_id,
                title=chunk.title,
                team=chunk.team,
                date=chunk.date,
                version=chunk.version,
                section_title=chunk.section_title,
                section_slug=chunk.section_slug,
                subsection_id=chunk.subsection_id,
                chapter_title=chapter,
                text=chunk.text,
                source_file=chunk.source_file,
            )
        )
    return updated