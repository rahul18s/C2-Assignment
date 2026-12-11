from __future__ import annotations

import argparse
import json
import sys

from ska.config import get_settings
from ska.ingest.chunk_builder import build_corpus_chunks
from ska.ingest.models import ChunkGranularity
from ska.retrieval.embeddings import get_embedder
from ska.retrieval.store import VectorIndex


def build_index(
    *,
    granularity: ChunkGranularity,
    use_fake_embedder: bool = False,
) -> dict:
    settings = get_settings()
    chunks = build_corpus_chunks(settings.ska_corpus_dir, granularity)
    embedder = get_embedder(use_fake=use_fake_embedder)
    index = VectorIndex(settings.ska_index_dir, granularity, embedder)
    return index.rebuild(chunks)


def _parse_granularity(value: str) -> ChunkGranularity:
    try:
        return ChunkGranularity(value.lower())
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "granularity must be 'section' or 'subsection'"
        ) from exc


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    default_granularity = _parse_granularity(settings.ska_chunk_granularity)

    parser = argparse.ArgumentParser(description="Build vector index from data/corpus")
    parser.add_argument(
        "--granularity",
        type=_parse_granularity,
        default=default_granularity,
        help="section (##) or subsection (### for handbook)",
    )
    parser.add_argument(
        "--fake-embeddings",
        action="store_true",
        help="Skip OpenAI; use deterministic local vectors (tests / offline)",
    )
    args = parser.parse_args(argv)

    try:
        manifest = build_index(granularity=args.granularity, use_fake_embedder=args.fake_embeddings)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())