from __future__ import annotations

from fastapi import HTTPException

from ska.access.errors import UNAUTHORIZED_MESSAGE


def api_key_from_request(
    *,
    body_api_key: str | None = None,
    x_api_key: str | None = None,
    authorization: str | None = None,
) -> str:
    """Resolve API key from header or JSON body (team never from the question)."""
    if x_api_key is not None and x_api_key.strip():
        return x_api_key.strip()

    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()

    if body_api_key is not None and str(body_api_key).strip():
        return str(body_api_key).strip()

    raise HTTPException(status_code=401, detail=UNAUTHORIZED_MESSAGE)