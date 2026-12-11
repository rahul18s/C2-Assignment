"""Phase 4 — MCP tools wired to KnowledgeService."""

from pathlib import Path

import anyio
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from ska.access.errors import NOT_FOUND_MESSAGE, UNAUTHORIZED_MESSAGE
from ska.config import get_settings
from ska.ingest.chunk_builder import build_corpus_chunks
from ska.ingest.models import ChunkGranularity
from ska.knowledge import KnowledgeService
from ska.mcp_server.handlers import ToolDispatcher, auth_http_status
from ska.mcp_server.server import create_server
from ska.retrieval.embeddings import DeterministicFakeEmbedder
from ska.retrieval.store import VectorIndex


@pytest.fixture
def corpus_dir() -> Path:
    return get_settings().ska_corpus_dir


@pytest.fixture
def section_index(tmp_path: Path, corpus_dir: Path) -> VectorIndex:
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    index = VectorIndex(tmp_path, ChunkGranularity.section, DeterministicFakeEmbedder())
    index.rebuild(chunks)
    return index


@pytest.fixture
def service(section_index: VectorIndex) -> KnowledgeService:
    return KnowledgeService(index=section_index)


@pytest.fixture
def dispatcher(service: KnowledgeService) -> ToolDispatcher:
    return ToolDispatcher(service)


@pytest.fixture(autouse=True)
def clear_settings_cache():
    yield
    get_settings.cache_clear()


def test_dispatcher_rejects_missing_key(dispatcher: ToolDispatcher):
    with pytest.raises(ToolError, match=UNAUTHORIZED_MESSAGE):
        dispatcher.list_sources(None)


def test_dispatcher_list_sources_hr(dispatcher: ToolDispatcher):
    payload = dispatcher.list_sources("hr_key")
    assert len(payload["sources"]) == 8


def test_dispatcher_get_section_acl(dispatcher: ToolDispatcher):
    with pytest.raises(ToolError, match=NOT_FOUND_MESSAGE):
        dispatcher.get_document_section("finance_key", "hr-salary-bands", "band-structure")


def test_auth_http_status_mapping():
    assert auth_http_status(ToolError(UNAUTHORIZED_MESSAGE)) == 401
    assert auth_http_status(ToolError(NOT_FOUND_MESSAGE)) == 404


async def _call(server, name: str, arguments: dict):
    return await server.call_tool(name, arguments)


def test_mcp_registers_three_tools(service: KnowledgeService):
    server = create_server(service=service)

    async def run():
        tools = await server.list_tools()
        names = {t.name for t in tools}
        assert names == {"search_knowledge", "list_sources", "get_document_section"}

    anyio.run(run)


@pytest.mark.parametrize(
    "tool_name,arguments",
    [
        ("search_knowledge", {"api_key": None, "query": "leave"}),
        ("list_sources", {"api_key": None}),
        (
            "get_document_section",
            {"api_key": None, "doc_id": "x", "section_id": "y"},
        ),
    ],
)
def test_mcp_a5_missing_key_401(tool_name: str, arguments: dict, service: KnowledgeService):
    server = create_server(service=service)

    async def run():
        with pytest.raises(ToolError) as err:
            await _call(server, tool_name, arguments)
        assert auth_http_status(err.value) == 401

    anyio.run(run)


def test_mcp_list_sources_via_call_tool(service: KnowledgeService):
    server = create_server(service=service)

    async def run():
        result = await _call(server, "list_sources", {"api_key": "general_key"})
        assert not result.is_error
        text = result.content[0].text if result.content else ""
        assert "sources" in text or "Employee" in text

    anyio.run(run)


def test_mcp_search_no_hr_for_finance(service: KnowledgeService, corpus_dir: Path):
    chunks = build_corpus_chunks(corpus_dir, ChunkGranularity.section)
    annual = next(c for c in chunks if c.doc_id == "hr-leave-policy")
    server = create_server(service=service)

    async def run():
        result = await _call(
            server,
            "search_knowledge",
            {"api_key": "finance_key", "query": annual.embedding_input(), "limit": 10},
        )
        assert not result.is_error
        blob = result.content[0].text if result.content else ""
        assert "hr-leave-policy" not in blob
        assert "hr-salary-bands" not in blob

    anyio.run(run)