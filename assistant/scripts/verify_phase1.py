#!/usr/bin/env python3
"""Phase 1 checklist — chunk stats and optional index build."""

from __future__ import annotations

import argparse
import sys

from ska.config import get_settings
from ska.ingest.chunk_builder import build_corpus_chunks
from ska.ingest.models import ChunkGranularity
from ska.ingest.versioning import filter_indexable_documents
from ska.corpus import load_all_metadata
from ska.ingest.index_build import build_index


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--build",
        action="store_true",
        help="Build index at data/index (add --fake-embeddings for offline)",
    )
    parser.add_argument("--fake-embeddings", action="store_true")
    parser.add_argument(
        "--granularity",
        choices=("section", "subsection"),
        default=None,
    )
    args = parser.parse_args()

    settings = get_settings()
    granularity = ChunkGranularity(
        args.granularity or settings.ska_chunk_granularity
    )

    metas = filter_indexable_documents(load_all_metadata(settings.ska_corpus_dir))
    chunks = build_corpus_chunks(settings.ska_corpus_dir, granularity)

    print("Phase 1 — ingest & index\n")
    print(f"Indexable documents: {len(metas)} (superseded leave v1 excluded)")
    print(f"Granularity:         {granularity.value}")
    print(f"Chunks produced:     {len(chunks)}\n")

    leave = [c for c in chunks if c.doc_id == "hr-leave-policy" and "Annual" in c.section_title]
    if leave:
        preview = "24 days" in leave[0].text
        print(f"Leave annual chunk uses v2 (24 days): {preview}")

    if args.build:
        try:
            manifest = build_index(
                granularity=granularity,
                use_fake_embedder=args.fake_embeddings,
            )
        except ValueError as exc:
            print(f"\nBuild failed: {exc}")
            return 1
        print(f"\nIndex written to {settings.ska_index_dir}")
        print(f"  chunks: {manifest['chunk_count']}")
        print(f"  model:  {manifest['embedding_model']}")

    print("\nRun: pytest tests/test_phase1_ingest.py -v")
    return 0


if __name__ == "__main__":
    sys.exit(main())