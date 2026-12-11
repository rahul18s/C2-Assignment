from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.errors import NotFoundError

from ska.corpus import teams_visible_to_api_team
from ska.config import Team
from ska.ingest.models import Chunk, ChunkGranularity
from ska.retrieval.embeddings import Embedder

MANIFEST_FILENAME = "manifest.json"
CHROMA_SUBDIR = "chroma"
EMBED_BATCH_SIZE = 64


def collection_name(granularity: ChunkGranularity) -> str:
    return f"ska_chunks_{granularity.value}"


class VectorIndex:
    def __init__(self, index_dir: Path, granularity: ChunkGranularity, embedder: Embedder) -> None:
        self.index_dir = index_dir
        self.granularity = granularity
        self.embedder = embedder
        self._chroma_path = index_dir / CHROMA_SUBDIR
        self._client = chromadb.PersistentClient(path=str(self._chroma_path))
        self._collection: Collection | None = None

    @property
    def collection(self) -> Collection:
        if self._collection is None:
            self._collection = self._client.get_or_create_collection(
                name=collection_name(self.granularity),
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def rebuild(self, chunks: list[Chunk]) -> dict[str, Any]:
        """Replace the collection contents and write manifest.json."""
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._chroma_path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self._chroma_path))
        name = collection_name(self.granularity)
        try:
            self._client.delete_collection(name)
        except (ValueError, NotFoundError):
            pass
        self._collection = self._client.create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

        if chunks:
            for start in range(0, len(chunks), EMBED_BATCH_SIZE):
                batch = chunks[start : start + EMBED_BATCH_SIZE]
                texts = [c.embedding_input() for c in batch]
                vectors = self.embedder.embed_texts(texts)
                self.collection.add(
                    ids=[c.chunk_id for c in batch],
                    documents=texts,
                    embeddings=vectors,
                    metadatas=[_chunk_metadata(c) for c in batch],
                )

        doc_ids = sorted({c.doc_id for c in chunks})
        manifest = {
            "granularity": self.granularity.value,
            "embedding_model": self.embedder.model_name,
            "chunk_count": len(chunks),
            "document_count": len(doc_ids),
            "doc_ids": doc_ids,
        }
        self.index_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = self.index_dir / MANIFEST_FILENAME
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        return manifest

    def load_manifest(self) -> dict[str, Any] | None:
        path = self.index_dir / MANIFEST_FILENAME
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def search(
        self,
        query: str,
        *,
        api_team: Team,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Vector search with server-side team filter on metadata."""
        allowed = teams_visible_to_api_team(api_team)
        where_filter: dict[str, Any] = {"team": {"$in": sorted(allowed)}}
        query_vector = self.embedder.embed_texts([query])[0]
        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=min(limit, max(self.collection.count(), 1)),
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )
        return _format_results(results)


def _chunk_metadata(chunk: Chunk) -> dict[str, str]:
    meta = {
        "doc_id": chunk.doc_id,
        "title": chunk.title,
        "team": chunk.team,
        "date": chunk.date,
        "version": chunk.version,
        "section_title": chunk.section_title,
        "section_slug": chunk.section_slug,
        "source_file": chunk.source_file,
    }
    if chunk.subsection_id:
        meta["subsection_id"] = chunk.subsection_id
    if chunk.chapter_title:
        meta["chapter_title"] = chunk.chapter_title
    return meta


def _format_results(results: dict[str, Any]) -> list[dict[str, Any]]:
    ids = results.get("ids", [[]])[0]
    distances = results.get("distances", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    documents = results.get("documents", [[]])[0]
    rows: list[dict[str, Any]] = []
    for chunk_id, distance, metadata, document in zip(ids, distances, metadatas, documents):
        rows.append(
            {
                "chunk_id": chunk_id,
                "distance": distance,
                "metadata": metadata,
                "document": document,
            }
        )
    return rows