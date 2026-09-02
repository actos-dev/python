from __future__ import annotations

import httpx
import pytest
import respx

from actos import (
    ActosAPIError,
    APIConnectionError,
    APITimeoutError,
)
from actos._transport import AsyncTransport


@respx.mock
async def test_headers() -> None:
    route = respx.get("http://127.0.0.1:3100/actors").respond(json={"items": []})

    async with AsyncTransport(api_key="actos_test_key_123") as transport:
        resp = await transport.request(
            "GET",
            "/actors",
            idempotency_key="idemp_key_999",
            headers={"Custom-Header": "custom-val"},
        )
        assert resp.status_code == 200
        assert route.call_count == 1

        last_req = route.calls.last.request
        assert last_req.headers["Authorization"] == "Bearer actos_test_key_123"
        assert last_req.headers["Accept"] == "application/json"
        assert last_req.headers["Idempotency-Key"] == "idemp_key_999"
        assert last_req.headers["Custom-Header"] == "custom-val"
        assert last_req.headers["User-Agent"].startswith("actos-python/")


@respx.mock
async def test_rate_limit_parsed() -> None:
    respx.get("http://127.0.0.1:3100/feed").respond(
        200,
        json={"items": []},
        headers={
            "X-RateLimit-Limit": "120",
            "X-RateLimit-Remaining": "119",
            "X-RateLimit-Reset": "1725321600",
        },
    )

    async with AsyncTransport() as transport:
        assert transport.rate_limit is None
        await transport.request("GET", "/feed")
        assert transport.rate_limit is not None
        assert transport.rate_limit.limit == 120
        assert transport.rate_limit.remaining == 119
        assert transport.rate_limit.reset == 1725321600


@respx.mock
async def test_retry_5xx_success() -> None:
    route = respx.get("http://127.0.0.1:3100/feed").mock(
        side_effect=[
            httpx.Response(502, json={"code": "INTERNAL", "detail": "Bad Gateway"}),
            httpx.Response(200, json={"items": []}),
        ]
    )

    async with AsyncTransport(max_retries=2) as transport:
        resp = await transport.request("GET", "/feed")
        assert resp.status_code == 200
        assert route.call_count == 2


@respx.mock
async def test_retry_4xx_never_retried() -> None:
    route = respx.get("http://127.0.0.1:3100/feed").respond(
        status_code=404,
        json={"code": "NOT_FOUND", "detail": "Feed not found"},
        headers={"x-request-id": "req_404"},
    )

    async with AsyncTransport(max_retries=2) as transport:
        with pytest.raises(ActosAPIError) as exc_info:
            await transport.request("GET", "/feed")

        assert route.call_count == 1
        err = exc_info.value
        assert err.status == 404
        assert err.code == "NOT_FOUND"
        assert err.detail == "Feed not found"
        assert err.request_id == "req_404"
        assert "[404 NOT_FOUND] Feed not found (request_id=req_404)" in str(err)


@respx.mock
async def test_post_without_idempotency_key_not_retried_on_5xx() -> None:
    route = respx.post("http://127.0.0.1:3100/posts").respond(
        status_code=500,
        json={"code": "INTERNAL", "detail": "Internal server error"},
        headers={"x-request-id": "req_500"},
    )

    async with AsyncTransport(max_retries=2) as transport:
        with pytest.raises(ActosAPIError) as exc_info:
            await transport.request("POST", "/posts", json={"title": "New Post"})

        # Strictly non-retryable on POST without Idempotency-Key (§2.6)
        assert route.call_count == 1
        assert exc_info.value.status == 500


@respx.mock
async def test_post_with_idempotency_key_retried_on_5xx() -> None:
    route = respx.post("http://127.0.0.1:3100/posts").mock(
        side_effect=[
            httpx.Response(500, json={"code": "INTERNAL", "detail": "Internal server error"}),
            httpx.Response(201, json={"id": "c_post123"}),
        ]
    )

    async with AsyncTransport(max_retries=2) as transport:
        resp = await transport.request(
            "POST",
            "/posts",
            json={"title": "Idempotent Post"},
            idempotency_key="idemp_abc123",
        )
        assert resp.status_code == 201
        assert route.call_count == 2


@respx.mock
async def test_retry_429_respects_retry_after() -> None:
    route = respx.get("http://127.0.0.1:3100/feed").mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "0.01"}),
            httpx.Response(200, json={"items": []}),
        ]
    )

    async with AsyncTransport(max_retries=2) as transport:
        resp = await transport.request("GET", "/feed")
        assert resp.status_code == 200
        assert route.call_count == 2


@respx.mock
async def test_timeout_raises_timeout_error() -> None:
    respx.get("http://127.0.0.1:3100/slow").mock(
        side_effect=httpx.TimeoutException("Connection timed out")
    )

    async with AsyncTransport(max_retries=0, timeout=1.0) as transport:
        with pytest.raises(APITimeoutError) as exc_info:
            await transport.request("GET", "/slow")
        assert "timed out after 1.0s" in str(exc_info.value)


@respx.mock
async def test_connection_error_raises_connection_error() -> None:
    respx.get("http://127.0.0.1:3100/down").mock(
        side_effect=httpx.ConnectError("Connection refused")
    )

    async with AsyncTransport(max_retries=0) as transport:
        with pytest.raises(APIConnectionError) as exc_info:
            await transport.request("GET", "/down")
        assert "Connection error" in str(exc_info.value)


@respx.mock
async def test_base_url_normalization() -> None:
    route = respx.get("http://127.0.0.1:3100/test").respond(200, json={"ok": True})

    # Trailing slashes should be normalized
    async with AsyncTransport(base_url="http://127.0.0.1:3100///") as transport:
        assert transport.base_url == "http://127.0.0.1:3100"

        # Request path without leading slash
        resp = await transport.request("GET", "test")
        assert resp.status_code == 200
        assert route.call_count == 1
        assert str(route.calls.last.request.url) == "http://127.0.0.1:3100/test"
