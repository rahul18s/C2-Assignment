from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from ska.knowledge.service import KnowledgeService
from ska.mcp_server.handlers import ToolDispatcher

_INSTRUCTIONS = (
    "Secure Knowledge Assistant — team-scoped document search. "
    "Always pass the caller API key as api_key (e.g. hr_key, finance_key, general_key). "
    "Team is never inferred from the user question."
)


def create_server(*, service: KnowledgeService | None = None) -> MCPServer:
    knowledge = service or KnowledgeService()
    dispatcher = ToolDispatcher(knowledge)
    server = MCPServer(
        "secure-knowledge-assistant",
        instructions=_INSTRUCTIONS,
    )

    @server.tool(
        description="Semantic search over policy documents visible to the API key's team.",
    )
    def search_knowledge(
        api_key: str | None,
        query: str,
        limit: int = 5,
    ) -> dict[str, object]:
        return dispatcher.search_knowledge(api_key, query, limit=limit)

    @server.tool(
        description="List document titles and metadata the API key may access.",
    )
    def list_sources(api_key: str | None) -> dict[str, object]:
        return dispatcher.list_sources(api_key)

    @server.tool(
        description="Fetch full markdown for one section by doc_id and section_id slug.",
    )
    def get_document_section(
        api_key: str | None,
        doc_id: str,
        section_id: str,
    ) -> dict[str, object]:
        return dispatcher.get_document_section(api_key, doc_id, section_id)

    return server