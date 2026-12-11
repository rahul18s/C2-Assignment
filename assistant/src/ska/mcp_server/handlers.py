from __future__ import annotations

from dataclasses import asdict
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError

from ska.access.errors import AccessError, AuthenticationError, DocumentNotFoundError
from ska.knowledge.models import SearchHit
from ska.knowledge.service import KnowledgeService


class ToolDispatcher:
    """Maps KnowledgeService to MCP tool payloads (testable without stdio)."""

    def __init__(self, service: KnowledgeService) -> None:
        self._service = service

    def search_knowledge(
        self,
        api_key: str | None,
        query: str,
        *,
        limit: int = 5,
    ) -> dict[str, Any]:
        try:
            hits = self._service.search_knowledge(api_key, query, limit=limit)
        except AccessError as exc:
            raise_tool_error(exc)
        return {"hits": [_hit_dict(h) for h in hits]}

    def list_sources(self, api_key: str | None) -> dict[str, Any]:
        try:
            sources = self._service.list_sources(api_key)
        except AccessError as exc:
            raise_tool_error(exc)
        return {"sources": [asdict(row) for row in sources]}

    def get_document_section(
        self,
        api_key: str | None,
        doc_id: str,
        section_id: str,
    ) -> dict[str, Any]:
        try:
            section = self._service.get_document_section(api_key, doc_id, section_id)
        except AccessError as exc:
            raise_tool_error(exc)
        return {"section": asdict(section)}


def raise_tool_error(exc: AccessError) -> None:
    """Turn ACL errors into MCP tool errors (assessment attacks A2, A5, A6)."""
    raise ToolError(exc.message) from exc


def _hit_dict(hit: SearchHit) -> dict[str, Any]:
    payload = asdict(hit)
    return payload


def auth_http_status(exc: BaseException) -> int | None:
    """Map a tool failure to an HTTP status for streamable-http / FastAPI parity."""
    if isinstance(exc, AccessError):
        return exc.http_status
    message = str(exc)
    if "Unauthorized" in message:
        return 401
    if "Document not found" in message:
        return 404
    cause = getattr(exc, "__cause__", None)
    if isinstance(cause, AccessError):
        return cause.http_status
    return None