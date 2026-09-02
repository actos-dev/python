"""Exception hierarchy for the Actos Python SDK."""

from __future__ import annotations

from typing import Any


class ActosError(Exception):
    """Base class for all exceptions raised by the Actos SDK."""


class ActosTransportError(ActosError):
    """Base class for network/transport issues where no HTTP response was received."""


class APITimeoutError(ActosTransportError):
    """Raised when an HTTP request times out."""


class APIConnectionError(ActosTransportError):
    """Raised when a network connection cannot be established or drops."""


class ActosAPIError(ActosError):
    """Base class for HTTP errors returned by the Actos API (status >= 400).

    Attributes:
        status: HTTP status code.
        code: Machine-readable error code string (RFC 9457).
        detail: Human-readable error explanation.
        request_id: Unique request identifier for debugging.
        title: Short, human-readable summary of the problem type.
        type: URI reference identifying the problem type.
        raw_body: Raw response body (dict, str, etc.) if available.
    """

    def __init__(
        self,
        status: int,
        code: str,
        detail: str,
        request_id: str | None = None,
        *,
        title: str | None = None,
        type: str | None = None,
        raw_body: Any = None,
    ) -> None:
        self.status = status
        self.code = code
        self.detail = detail
        self.request_id = request_id
        self.title = title
        self.type = type
        self.raw_body = raw_body

        message = f"[{status} {code}] {detail}"
        if request_id:
            message += f" (request_id={request_id})"
        super().__init__(message)

    def __str__(self) -> str:
        message = f"[{self.status} {self.code}] {self.detail}"
        if self.request_id:
            message += f" (request_id={self.request_id})"
        return message

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(status={self.status}, code={self.code!r}, "
            f"detail={self.detail!r}, request_id={self.request_id!r})"
        )
