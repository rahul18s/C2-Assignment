#!/usr/bin/env python3
"""Phase 4 — MCP tool registration and auth (in-process, no stdio)."""

from __future__ import annotations

import sys

import anyio

from ska.knowledge import KnowledgeService
from ska.mcp_server.handlers import auth_http_status
from ska.mcp_server.server import create_server
from mcp.server.mcpserver.exceptions import ToolError


async def _run_checks() -> list[str]:
    errors: list[str] = []
    service = KnowledgeService()
    server = create_server(service=service)

    tools = await server.list_tools()
    names = {t.name for t in tools}
    expected = {"search_knowledge", "list_sources", "get_document_section"}
    if names != expected:
        errors.append(f"Expected tools {expected}, got {names}")

    for tool in sorted(expected):
        try:
            if tool == "search_knowledge":
                await server.call_tool(tool, {"api_key": None, "query": "test"})
            elif tool == "list_sources":
                await server.call_tool(tool, {"api_key": None})
            else:
                await server.call_tool(
                    tool,
                    {"api_key": None, "doc_id": "x", "section_id": "y"},
                )
            errors.append(f"{tool}: expected auth failure with no api_key")
        except ToolError as exc:
            if auth_http_status(exc) != 401:
                errors.append(f"{tool}: expected 401-class auth, got {exc!r}")

    result = await server.call_tool("list_sources", {"api_key": "hr_key"})
    if result.is_error:
        errors.append("list_sources hr_key returned is_error=True")

    return errors


def main() -> int:
    print("Phase 4 — MCP server\n")
    errors = anyio.run(_run_checks)

    print("Tools: search_knowledge, list_sources, get_document_section")
    print("Auth (no api_key): 401-class ToolError on each tool")

    if errors:
        print("\nFAILED:")
        for item in errors:
            print(f"  - {item}")
        return 1

    print("\nPASSED: MCP wiring looks good.")
    print("\nRun server (stdio for Claude/Cursor):")
    print("  ska-mcp")
    print("  # or: python -m ska.mcp_server --transport streamable-http --port 8000")
    print(
        "\npytest tests/test_phase0_setup.py tests/test_phase1_ingest.py "
        "tests/test_phase2_acl.py tests/test_phase3_retrieval.py tests/test_phase4_mcp.py "
        "-v -m 'not integration'"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())