from __future__ import annotations

from ska.config import Team
from ska.knowledge.models import SearchHit
from ska.retrieval.rerank import rerank_hits
from ska.retrieval.store import VectorIndex

OVERSAMPLE_FACTOR = 3


def search_knowledge(
    api_team: Team,
    query: str,
    index: VectorIndex,
    *,
    limit: int = 5,
) -> list[SearchHit]:
    """Embed, vector search with team metadata filter, then rerank."""
    query = query.strip()
    if not query:
        return []

    pool_size = max(limit, limit * OVERSAMPLE_FACTOR)
    raw_hits = index.search(query, api_team=api_team, limit=pool_size)
    return rerank_hits(query, raw_hits, limit=limit)