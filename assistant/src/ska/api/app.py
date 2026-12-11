from __future__ import annotations

from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse

from ska.access.errors import AccessError
from ska.agent.graph import run_ask
from ska.agent.llm import ChatClient, get_chat_client
from ska.api.auth import api_key_from_request
from ska.api.schemas import AskRequest, AskResponseBody
from ska.config import Settings, get_settings
from ska.knowledge.service import KnowledgeService


class AppResources:
    """Shared services for request handlers (overridable in tests)."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        service: KnowledgeService | None = None,
        llm: ChatClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.service = service or KnowledgeService(settings=self.settings)
        self._llm_override = llm

    def chat_client(self) -> ChatClient:
        if self._llm_override is not None:
            return self._llm_override
        return get_chat_client(use_fake=self.settings.ska_use_fake_llm)


def create_app(*, resources: AppResources | None = None) -> FastAPI:
    bundle = resources or AppResources()

    app = FastAPI(
        title="Secure Knowledge Assistant",
        description="Team-scoped RAG API — team is derived from the API key only.",
        version="0.1.0",
    )
    app.state.resources = bundle

    @app.exception_handler(AccessError)
    async def access_error_handler(_request: Request, exc: AccessError) -> JSONResponse:
        return JSONResponse(status_code=exc.http_status, content={"detail": exc.message})

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/ask", response_model=AskResponseBody)
    def ask(
        payload: AskRequest,
        x_api_key: str | None = Header(default=None, alias="X-API-Key"),
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> AskResponseBody:
        api_key = api_key_from_request(
            body_api_key=payload.api_key,
            x_api_key=x_api_key,
            authorization=authorization,
        )
        res = bundle
        response = run_ask(
            api_key,
            payload.question,
            service=res.service,
            llm=res.chat_client(),
            settings=res.settings,
        )

        return AskResponseBody(
            answer=response.answer,
            citations=response.citation_strings(),
            refused=response.refused,
            query_rewritten=response.query_rewritten,
        )

    return app


def create_default_app() -> FastAPI:
    """ASGI entry for uvicorn (ska-api / docker)."""
    return create_app()