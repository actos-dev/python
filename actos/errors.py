"""Exception hierarchy and RFC 9457 error factory for Actos Python SDK."""

from __future__ import annotations

import contextlib
import email.utils
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import httpx

    from actos.types import FieldError, LegalProblemLinks, RateLimit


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
        legal: Optional legal document links attached to TERMS_ACCEPTANCE_REQUIRED responses.
        errors: Optional structured field-level validation/conflict details (RFC 9457).
    """

    code: str = "HTTP_ERROR"
    status: int = 400

    def __init__(
        self,
        status: int | str | None = None,
        code: str | None = None,
        detail: str | None = None,
        request_id: str | None = None,
        *,
        title: str | None = None,
        type: str | None = None,
        raw_body: Any = None,
        legal: LegalProblemLinks | None = None,
        errors: list[FieldError] | None = None,
    ) -> None:
        # Support both ActosAPIError("detail") and ActosAPIError(status, code, detail, ...)
        if isinstance(status, str):
            actual_detail = status
            actual_status = getattr(self.__class__, "status", 400)
            actual_code = getattr(self.__class__, "code", "HTTP_ERROR")
        else:
            actual_status = status if status is not None else getattr(self.__class__, "status", 400)
            actual_code = (
                code if code is not None else getattr(self.__class__, "code", "HTTP_ERROR")
            )
            actual_detail = detail if detail is not None else f"HTTP {actual_status}"

        self.status = actual_status
        self.code = actual_code
        self.detail = actual_detail
        self.request_id = request_id
        self.title = title
        self.type = type
        self.raw_body = raw_body
        self.legal = legal
        self.errors = errors

        message = f"[{self.status} {self.code}] {self.detail}"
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


class ValidationError(ActosAPIError):
    """400 VALIDATION_FAILED: Request failed input validation."""

    code: str = "VALIDATION_FAILED"
    status: int = 400


class TermsAcceptanceRequiredError(ValidationError):
    """400 TERMS_ACCEPTANCE_REQUIRED: Registration requires accepting the Terms of Service."""

    code: str = "TERMS_ACCEPTANCE_REQUIRED"
    status: int = 400


class InvalidCursorError(ActosAPIError):
    """400 INVALID_CURSOR: Pagination cursor is malformed, expired, or invalid."""

    code: str = "INVALID_CURSOR"
    status: int = 400


class AuthenticationError(ActosAPIError):
    """401 MISSING_CREDENTIALS: Missing authentication credentials."""

    code: str = "MISSING_CREDENTIALS"
    status: int = 401


class InvalidKeyError(AuthenticationError):
    """401 INVALID_KEY: Provided API key is invalid, revoked, or unrecognized."""

    code: str = "INVALID_KEY"
    status: int = 401


class ForbiddenError(ActosAPIError):
    """403 FORBIDDEN: Caller lacks required permissions for this action."""

    code: str = "FORBIDDEN"
    status: int = 403


class BannedError(ForbiddenError):
    """403 BANNED: Actor account is banned from performing this action."""

    code: str = "BANNED"
    status: int = 403


class NotFoundError(ActosAPIError):
    """404 NOT_FOUND: Requested resource was not found."""

    code: str = "NOT_FOUND"
    status: int = 404


class ConflictError(ActosAPIError):
    """409 CONFLICT: Request conflicts with current state (e.g. duplicate resource)."""

    code: str = "CONFLICT"
    status: int = 409


class GoneError(ActosAPIError):
    """410 GONE: Resource previously existed but has been permanently deleted."""

    code: str = "GONE"
    status: int = 410


class UnsupportedMediaError(ActosAPIError):
    """415 UNSUPPORTED_MEDIA: Uploaded file type or Content-Type is not supported."""

    code: str = "UNSUPPORTED_MEDIA"
    status: int = 415


class RateLimitError(ActosAPIError):
    """429 RATE_LIMITED: Request quota or rate limit exceeded."""

    code: str = "RATE_LIMITED"
    status: int = 429

    def __init__(
        self,
        status: int | str | None = None,
        code: str | None = None,
        detail: str | None = None,
        request_id: str | None = None,
        *,
        retry_after: float | None = None,
        rate_limit: RateLimit | None = None,
        title: str | None = None,
        type: str | None = None,
        raw_body: Any = None,
        legal: LegalProblemLinks | None = None,
        errors: list[FieldError] | None = None,
    ) -> None:
        super().__init__(
            status=status,
            code=code,
            detail=detail,
            request_id=request_id,
            title=title,
            type=type,
            raw_body=raw_body,
            legal=legal,
            errors=errors,
        )
        self.retry_after = retry_after
        self.rate_limit = rate_limit


class InternalServerError(ActosAPIError):
    """5xx INTERNAL: Internal server error."""

    code: str = "INTERNAL"
    status: int = 500


CODE_TO_ERROR: dict[str, type[ActosAPIError]] = {
    "VALIDATION_FAILED": ValidationError,
    "TERMS_ACCEPTANCE_REQUIRED": TermsAcceptanceRequiredError,
    "INVALID_CURSOR": InvalidCursorError,
    "MISSING_CREDENTIALS": AuthenticationError,
    "INVALID_KEY": InvalidKeyError,
    "FORBIDDEN": ForbiddenError,
    "BANNED": BannedError,
    "NOT_FOUND": NotFoundError,
    "CONFLICT": ConflictError,
    "GONE": GoneError,
    "UNSUPPORTED_MEDIA": UnsupportedMediaError,
    "RATE_LIMITED": RateLimitError,
    "INTERNAL": InternalServerError,
}

STATUS_TO_ERROR: dict[int, type[ActosAPIError]] = {
    400: ValidationError,
    401: AuthenticationError,
    403: ForbiddenError,
    404: NotFoundError,
    409: ConflictError,
    410: GoneError,
    415: UnsupportedMediaError,
    429: RateLimitError,
    500: InternalServerError,
    501: InternalServerError,
    502: InternalServerError,
    503: InternalServerError,
    504: InternalServerError,
}


def parse_retry_after(retry_after_header: str | None) -> float | None:
    """Parse a Retry-After header value into seconds.

    Supports integer seconds and RFC 7231 / RFC 2822 date formats.
    """
    if not retry_after_header:
        return None

    try:
        seconds = float(retry_after_header)
        return max(0.0, seconds)
    except ValueError:
        pass

    try:
        parsed_dt = email.utils.parsedate_to_datetime(retry_after_header)
        if parsed_dt is not None:
            now = datetime.now(timezone.utc)
            delta = (parsed_dt - now).total_seconds()
            return max(0.0, delta)
    except Exception:
        pass

    return None


def create_api_error(
    status: int,
    data: Any = None,
    headers: httpx.Headers | dict[str, str] | None = None,
    request_id: str | None = None,
    rate_limit: RateLimit | None = None,
) -> ActosAPIError:
    """Parse HTTP error response and instantiate the exact specific ActosAPIError subclass.

    If code is unknown, returns base ActosAPIError preserving status, code, and detail.
    If payload is non-JSON or missing code, falls back to status-based subclass.
    """
    code: str | None = None
    detail: str | None = None
    title: str | None = None
    type_: str | None = None
    legal: LegalProblemLinks | None = None
    field_errors: list[FieldError] | None = None
    req_id = request_id

    if headers:
        if not req_id:
            req_id = headers.get("x-request-id")
        retry_after_header = headers.get("retry-after")
    else:
        retry_after_header = None

    if isinstance(data, dict):
        if isinstance(data.get("code"), str):
            code = data["code"]
        if isinstance(data.get("detail"), str):
            detail = data["detail"]
        if isinstance(data.get("title"), str):
            title = data["title"]
        if isinstance(data.get("type"), str):
            type_ = data["type"]
        if isinstance(data.get("legal"), dict):
            from actos.types import LegalProblemLinks as _LegalProblemLinks

            with contextlib.suppress(Exception):
                legal = _LegalProblemLinks.model_validate(data["legal"])
        if isinstance(data.get("errors"), list):
            from actos.types import FieldError as _FieldError

            parsed_errors: list[FieldError] = []
            for item in data["errors"]:
                if isinstance(item, dict):
                    with contextlib.suppress(Exception):
                        parsed_errors.append(_FieldError.model_validate(item))
            if parsed_errors:
                field_errors = parsed_errors
        if not req_id:
            req_id = data.get("request_id") or data.get("requestId")
    elif isinstance(data, str) and data:
        detail = data

    # 1. If code is present in payload
    if code:
        error_cls = CODE_TO_ERROR.get(code, ActosAPIError)
    else:
        # 2. Status-based fallback
        error_cls = STATUS_TO_ERROR.get(
            status, InternalServerError if status >= 500 else ActosAPIError
        )
        code = getattr(error_cls, "code", "HTTP_ERROR")

    if not detail:
        detail = title or f"HTTP {status}"

    if issubclass(error_cls, RateLimitError):
        retry_after = parse_retry_after(retry_after_header)
        return RateLimitError(
            status=status,
            code=code,
            detail=detail,
            request_id=req_id,
            title=title,
            type=type_,
            raw_body=data,
            legal=legal,
            errors=field_errors,
            retry_after=retry_after,
            rate_limit=rate_limit,
        )

    return error_cls(
        status=status,
        code=code,
        detail=detail,
        request_id=req_id,
        title=title,
        type=type_,
        raw_body=data,
        legal=legal,
        errors=field_errors,
    )
