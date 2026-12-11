"""HTTP-oriented errors for ACL (uniform messages for security tests)."""

from __future__ import annotations

UNAUTHORIZED_MESSAGE = "Unauthorized"
NOT_FOUND_MESSAGE = "Document not found."


class AccessError(Exception):
    """Base for client-facing access failures."""

    http_status: int

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class AuthenticationError(AccessError):
    """Missing, invalid, or revoked API key (attacks A5, A6)."""

    http_status = 401

    def __init__(self, message: str = UNAUTHORIZED_MESSAGE) -> None:
        super().__init__(message)


class DocumentNotFoundError(AccessError):
    """Unknown doc/section or caller lacks access — same text for both (attack A2)."""

    http_status = 404

    def __init__(self, message: str = NOT_FOUND_MESSAGE) -> None:
        super().__init__(message)