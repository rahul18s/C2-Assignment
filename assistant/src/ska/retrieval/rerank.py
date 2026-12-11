from __future__ import annotations

import re
from typing import Any

from ska.knowledge.models import SearchHit

_TOKEN = re.compile(r"[a-z0-9]+")
_SNIPPET_MAX = 280


def rerank_hits(query: str, hits: list[dict[str, Any]], *, limit: int) -> list[SearchHit]:
    """Re-score vector hits with light lexical overlap (no extra API calls)."""
    if not hits or limit <= 0:
        return []

    query_tokens = _tokenize(query)
    ranked: list[tuple[float, dict[str, Any]]] = []

    for hit in hits:
        distance = float(hit.get("distance", 1.0))
        vector_score = max(0.0, 1.0 - distance)
        document = str(hit.get("document") or "")
        overlap = _token_overlap(query_tokens, _tokenize(document))
        combined = (0.8 * vector_score) + (0.2 * overlap)
        ranked.append((combined, hit))

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    top = ranked[:limit]

    results: list[SearchHit] = []
    for score, hit in top:
        meta = hit.get("metadata") or {}
        document = str(hit.get("document") or "")
        results.append(
            SearchHit(
                doc_id=str(meta.get("doc_id", "")),
                title=str(meta.get("title", "")),
                section_id=str(meta.get("section_slug", "")),
                section_title=str(meta.get("section_title", "")),
                snippet=make_snippet(document),
                score=round(score, 4),
                subsection_id=meta.get("subsection_id") or None,
                chapter_title=meta.get("chapter_title") or None,
            )
        )
    return results


def make_snippet(document: str, max_len: int = _SNIPPET_MAX) -> str:
    lines = [ln for ln in document.splitlines() if not ln.strip().startswith("#")]
    body = "\n".join(lines).strip() or document.strip()
    body = re.sub(r"\s+", " ", body)
    if len(body) <= max_len:
        return body
    return body[: max_len - 3].rstrip() + "..."


def _tokenize(text: str) -> set[str]:
    return set(_TOKEN.findall(text.lower()))


def _token_overlap(left: set[str], right: set[str]) -> float:
    if not left:
        return 0.0
    return len(left & right) / len(left)