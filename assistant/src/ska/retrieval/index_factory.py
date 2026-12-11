from __future__ import annotations

import json
from pathlib import Path

from ska.config import Settings, get_settings
from ska.ingest.models import ChunkGranularity
from ska.retrieval.embeddings import DeterministicFakeEmbedder, OpenAIEmbedder
from ska.retrieval.store import MANIFEST_FILENAME, VectorIndex


class IndexNotBuiltError(FileNotFoundError):
    """Raised when data/index/manifest.json is missing."""


def open_vector_index(
    settings: Settings | None = None,
    *,
    index_dir: Path | None = None,
    use_fake_embedder: bool | None = None,
) -> VectorIndex:
    cfg = settings or get_settings()
    root = index_dir or cfg.ska_index_dir
    manifest_path = root / MANIFEST_FILENAME
    if not manifest_path.is_file():
        raise IndexNotBuiltError(
            f"No index at {manifest_path}; run ska-index or verify_phase1.py --build"
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    granularity = ChunkGranularity(manifest["granularity"])
    model_name = str(manifest.get("embedding_model", ""))

    if use_fake_embedder is None:
        use_fake = model_name == "fake-embed"
    else:
        use_fake = use_fake_embedder

    if use_fake:
        embedder = DeterministicFakeEmbedder(model=model_name or "fake-embed")
    else:
        if not cfg.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required to query this index")
        embedder = OpenAIEmbedder(model_name, cfg.openai_api_key)

    return VectorIndex(root, granularity, embedder)