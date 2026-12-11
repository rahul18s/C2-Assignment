from dataclasses import dataclass
from enum import Enum


class ChunkGranularity(str, Enum):
    """How to split markdown bodies for retrieval (Part G compares these)."""

    section = "section"  # split on ##
    subsection = "subsection"  # split on ### when present, else ##


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    section_title: str
    section_slug: str
    subsection_id: str | None
    chapter_title: str | None
    text: str
    source_file: str

    def embedding_input(self) -> str:
        header = f"{self.title} — {self.section_title}"
        if self.subsection_id and self.chapter_title:
            header = f"{self.title} — {self.chapter_title}, {self.subsection_id}"
        return f"{header}\n\n{self.text}"