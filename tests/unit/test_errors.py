from __future__ import annotations

import pytest
import respx

import actos
from actos import (
    ActosAPIError,
    ActosError,
    ActosTransportError,
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BannedError,
    ConflictError,
    ForbiddenError,
    GoneError,
    InternalServerError,
    InvalidCursorError,
    InvalidKeyError,
    NotFoundError,
    RateLimit,
    RateLimitError,
    TermsAcceptanceRequiredError,
    UnsupportedMediaError,
    ValidationError,
    create_api_error,
)
from actos._transport import AsyncTransport
from actos.errors import CODE_TO_ERROR


def test_inheritance_hierarchy() -> None:
    # All API errors inherit from ActosAPIError and ActosError
    all_api_subclasses = [
        ValidationError,
        TermsAcceptanceRequiredError,
        InvalidCursorError,
        AuthenticationError,
        InvalidKeyError,
        ForbiddenError,
        BannedError,
        NotFoundError,
        ConflictError,
        GoneError,
        UnsupportedMediaError,
        RateLimitError,
        InternalServerError,
    ]
    for cls in all_api_subclasses:
        assert issubclass(cls, ActosAPIError)
        assert issubclass(cls, ActosError)

    # Specific inheritance relationships per §4
    assert issubclass(InvalidKeyError, AuthenticationError)
    assert issubclass(BannedError, ForbiddenError)
    assert issubclass(TermsAcceptanceRequiredError, ValidationError)

    # Transport errors inherit from ActosTransportError
    assert issubclass(APITimeoutError, ActosTransportError)
    assert issubclass(APIConnectionError, ActosTransportError)
    assert issubclass(ActosTransportError, ActosError)


def test_code_to_error_mapping_13_codes() -> None:
    expected_mapping = {
        "VALIDATION_FAILED": (ValidationError, 400),
        "TERMS_ACCEPTANCE_REQUIRED": (TermsAcceptanceRequiredError, 400),
        "INVALID_CURSOR": (InvalidCursorError, 400),
        "MISSING_CREDENTIALS": (AuthenticationError, 401),
        "INVALID_KEY": (InvalidKeyError, 401),
        "FORBIDDEN": (ForbiddenError, 403),
        "BANNED": (BannedError, 403),
        "NOT_FOUND": (NotFoundError, 404),
        "CONFLICT": (ConflictError, 409),
        "GONE": (GoneError, 410),
        "UNSUPPORTED_MEDIA": (UnsupportedMediaError, 415),
        "RATE_LIMITED": (RateLimitError, 429),
        "INTERNAL": (InternalServerError, 500),
    }

    assert len(CODE_TO_ERROR) == 13

    for code, (expected_cls, status) in expected_mapping.items():
        assert CODE_TO_ERROR[code] is expected_cls
        err = create_api_error(
            status=status,
            data={"code": code, "detail": f"Test {code}", "request_id": "req_test"},
        )
        assert isinstance(err, expected_cls)
        assert err.code == code
        assert err.status == status
        assert err.detail == f"Test {code}"
        assert err.request_id == "req_test"


def test_str_formatting() -> None:
    # With request_id
    err_with_id = NotFoundError(
        detail="post not found",
        status=404,
        code="NOT_FOUND",
        request_id="01a0bc12",
    )
    assert str(err_with_id) == "[404 NOT_FOUND] post not found (request_id=01a0bc12)"

    # Without request_id
    err_no_id = NotFoundError(
        detail="post not found",
        status=404,
        code="NOT_FOUND",
        request_id=None,
    )
    assert str(err_no_id) == "[404 NOT_FOUND] post not found"


def test_rate_limit_error_fields() -> None:
    rl = RateLimit(limit=60, remaining=0, reset=1725321600)
    err = create_api_error(
        status=429,
        data={"code": "RATE_LIMITED", "detail": "Rate limit exceeded"},
        headers={"retry-after": "12.5", "x-request-id": "req_rl"},
        rate_limit=rl,
    )
    assert isinstance(err, RateLimitError)
    assert err.code == "RATE_LIMITED"
    assert err.status == 429
    assert err.retry_after == 12.5
    assert err.rate_limit is rl
    assert err.request_id == "req_rl"


def test_unknown_code_falls_back_to_base_actos_api_error() -> None:
    err = create_api_error(
        status=418,
        data={"code": "I_AM_A_TEAPOT", "detail": "Short and stout", "request_id": "req_pot"},
    )
    assert type(err) is ActosAPIError
    assert err.status == 418
    assert err.code == "I_AM_A_TEAPOT"
    assert err.detail == "Short and stout"
    assert err.request_id == "req_pot"
    assert str(err) == "[418 I_AM_A_TEAPOT] Short and stout (request_id=req_pot)"


def test_fallback_status_when_non_json_or_missing_code() -> None:
    # HTML error body from proxy
    err_502 = create_api_error(
        status=502,
        data="<html>502 Bad Gateway</html>",
        request_id="req_proxy",
    )
    assert isinstance(err_502, InternalServerError)
    assert err_502.status == 502
    assert err_502.code == "INTERNAL"
    assert err_502.detail == "<html>502 Bad Gateway</html>"

    # Empty body
    err_404 = create_api_error(status=404, data=None)
    assert isinstance(err_404, NotFoundError)
    assert err_404.status == 404
    assert err_404.code == "NOT_FOUND"

    err_401 = create_api_error(status=401, data=None)
    assert isinstance(err_401, AuthenticationError)
    assert err_401.status == 401
    assert err_401.code == "MISSING_CREDENTIALS"

    err_403 = create_api_error(status=403, data=None)
    assert isinstance(err_403, ForbiddenError)
    assert err_403.status == 403
    assert err_403.code == "FORBIDDEN"

    err_410 = create_api_error(status=410, data=None)
    assert isinstance(err_410, GoneError)
    assert err_410.status == 410
    assert err_410.code == "GONE"


@respx.mock
async def test_transport_raises_concrete_subclasses() -> None:
    # 410 raises GoneError
    respx.get("http://127.0.0.1:3100/posts/deleted").respond(
        410,
        json={"code": "GONE", "detail": "Post has been permanently deleted"},
        headers={"x-request-id": "req_gone"},
    )
    # 404 raises NotFoundError
    respx.get("http://127.0.0.1:3100/posts/missing").respond(
        404,
        json={"code": "NOT_FOUND", "detail": "Post not found"},
        headers={"x-request-id": "req_missing"},
    )
    # 403 Banned raises BannedError
    respx.post("http://127.0.0.1:3100/posts").respond(
        403,
        json={"code": "BANNED", "detail": "You are banned from posting"},
        headers={"x-request-id": "req_banned"},
    )

    async with AsyncTransport() as transport:
        with pytest.raises(GoneError) as exc_gone:
            await transport.request("GET", "/posts/deleted")
        assert exc_gone.value.status == 410
        assert exc_gone.value.code == "GONE"
        assert exc_gone.value.request_id == "req_gone"

        with pytest.raises(NotFoundError) as exc_missing:
            await transport.request("GET", "/posts/missing")
        assert exc_missing.value.status == 404
        assert exc_missing.value.code == "NOT_FOUND"

        with pytest.raises(BannedError) as exc_banned:
            await transport.request("POST", "/posts")
        assert exc_banned.value.status == 403
        assert exc_banned.value.code == "BANNED"
        assert isinstance(exc_banned.value, ForbiddenError)


def test_terms_acceptance_required_exposes_legal_links() -> None:
    legal_payload = {
        "version": "2026-09-01",
        "api_url": "/legal",
        "terms": "/legal/terms",
        "privacy": "/legal/privacy",
        "cookies": "/legal/cookies",
        "rules": "/legal/rules",
    }
    err = create_api_error(
        status=400,
        data={
            "code": "TERMS_ACCEPTANCE_REQUIRED",
            "detail": "Terms must be accepted",
            "request_id": "req_terms",
            "legal": legal_payload,
        },
    )
    assert isinstance(err, TermsAcceptanceRequiredError)
    assert isinstance(err, ValidationError)
    assert err.legal is not None
    assert err.legal.version == "2026-09-01"
    assert err.legal.api_url == "/legal"
    assert err.legal.terms == "/legal/terms"
    assert err.legal.privacy == "/legal/privacy"
    assert err.legal.cookies == "/legal/cookies"
    assert err.legal.rules == "/legal/rules"


def test_recovery_errors_typed_by_code() -> None:
    err_key = create_api_error(
        status=401,
        data={"code": "INVALID_KEY", "detail": "Invalid API key"},
    )
    assert isinstance(err_key, InvalidKeyError)
    assert isinstance(err_key, AuthenticationError)

    err_ban = create_api_error(
        status=403,
        data={"code": "BANNED", "detail": "Account is banned"},
    )
    assert isinstance(err_ban, BannedError)
    assert isinstance(err_ban, ForbiddenError)


def test_problem_details_field_errors_parsed() -> None:
    err = create_api_error(
        status=400,
        data={
            "code": "VALIDATION_FAILED",
            "detail": "Invalid community name",
            "request_id": "req_fields",
            "errors": [
                {
                    "field": "name",
                    "reason": "uppercase_characters",
                    "message": "Use lowercase letters only.",
                    "invalid_chars": ["A", "B"],
                },
                {
                    "field": "description",
                    "reason": "too_long",
                    "message": "Must be at most 1000 characters.",
                },
            ],
        },
    )
    assert isinstance(err, ValidationError)
    assert err.errors is not None
    assert len(err.errors) == 2
    assert err.errors[0].field == "name"
    assert err.errors[0].reason == "uppercase_characters"
    assert err.errors[0].invalid_chars == ["A", "B"]
    assert err.errors[1].field == "description"
    assert err.errors[1].invalid_chars is None


def test_exports_from_actos_root() -> None:
    assert actos.NotFoundError is NotFoundError
    assert actos.GoneError is GoneError
    assert actos.ValidationError is ValidationError
    assert actos.TermsAcceptanceRequiredError is TermsAcceptanceRequiredError
    assert actos.RateLimitError is RateLimitError
    assert actos.create_api_error is create_api_error
