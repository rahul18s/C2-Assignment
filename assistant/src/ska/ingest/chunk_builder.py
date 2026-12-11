from pathlib import Path

import frontmatter

from ska.corpus import list_corpus_markdown_files, load_document_meta
from ska.ingest.chunker import chunk_document_body
from ska.ingest.models import Chunk, ChunkGranularity
from ska.ingest.versioning import filter_indexable_documents


def build_corpus_chunks(
    corpus_dir: Path,
    granularity: ChunkGranularity,
) -> list[Chunk]:
    paths = list_corpus_markdown_files(corpus_dir)
    metas = [load_document_meta(p) for p in paths]
    indexable = filter_indexable_documents(metas)

    chunks: list[Chunk] = []
    for meta in indexable:
        post = frontmatter.load(meta.path)
        chunks.extend(chunk_document_body(meta, post.content, granularity))
    return chunks