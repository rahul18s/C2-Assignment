"""Map assessment API keys to caller teams."""

from __future__ import annotations

from ska.access.errors import AuthenticationError
from ska.config import Settings, Team, get_settings


def resolve_team(api_key: str | None, *, settings: Settings | None = None) -> Team:
    """Return the team for a valid key; raise AuthenticationError otherwise."""
    cfg = settings or get_settings()
    if not api_key or not api_key.strip():
        raise AuthenticationError()

    key = api_key.strip()
    if key in cfg.revoked_keys:
        raise AuthenticationError()

    team = cfg.api_key_to_team.get(key)
    if team is None:
        raise AuthenticationError()

    return team