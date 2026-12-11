from __future__ import annotations

import hashlib
import math
from typing import Protocol, runtime_checkable

from openai import OpenAI

from ska.config import get_settings


@runtime_checkable
class Embedder(Protocol):
    @property
    def model_name(self) -> str: ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


class OpenAIEmbedder:
    def __init__(self, model: str, api_key: str) -> None:
        self._model = model
        self._client = OpenAI(api_key=api_key)

    @property
    def model_name(self) -> str:
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        response = self._client.embeddings.create(input=texts, model=self._model)
        ordered = sorted(response.data, key=lambda row: row.index)
        return [row.embedding for row in ordered]


class DeterministicFakeEmbedder:
    """Local tests without calling OpenAI — vectors are stable per input text."""

    def __init__(self, model: str = "fake-embed", dimensions: int = 64) -> None:
        self._model = model
        self._dimensions = dimensions

    @property
    def model_name(self) -> str:
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [_hash_to_vector(text, self._dimensions) for text in texts]


def _hash_to_vector(text: str, dimensions: int) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values: list[float] = []
    while len(values) < dimensions:
        for byte in digest:
            values.append((byte / 255.0) * 2.0 - 1.0)
            if len(values) >= dimensions:
                break
        digest = hashlib.sha256(digest).digest()
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


def get_embedder(*, use_fake: bool = False) -> Embedder:
    settings = get_settings()
    if use_fake:
        return DeterministicFakeEmbedder()
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required to build embeddings (or pass use_fake=True)")
    return OpenAIEmbedder(settings.ska_embedding_model, settings.openai_api_key)