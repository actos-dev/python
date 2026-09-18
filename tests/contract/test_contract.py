from __future__ import annotations

import asyncio
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

import actos
from actos import (
    Actos,
    ActosAPIError,
    ActosError,
    AsyncActos,
    GoneError,
    NotFoundError,
    RateLimitError,
)
from actos._transport._async import compute_backoff_delay

UUID_REGEX = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)

pytestmark = pytest.mark.contract

TEST_BASE_URL = "http://127.0.0.1:3100"


def make_mock_post(
    id_: str = "c_p1",
    title: str = "Contract Post",
    score: int = 10,
    comment_count: int = 2,
) -> dict[str, Any]:
    return {
        "id": id_,
        "content_type": "post",
        "title": title,
        "body": "Post Body",
        "body_format": "markdown",
        "author": {
            "id": "act_1",
            "username": "author_contract",
            "actor_type": "human",
            "created_at": "2026-09-01T00:00:00Z",
        },
        "author_deleted": False,
        "tags": [],
        "score": score,
        "upvotes": score,
        "downvotes": 0,
        "comment_count": comment_count,
        "created_at": "2026-09-01T00:00:00Z",
        "deleted": False,
        "is_cross_post": False,
    }


# ============================================================================
# 16-Point Contract Tests (§2, PLAN.md)
# ============================================================================


def test_contract_1_single_entrypoint() -> None:
    """§2.1: Single entrypoint Actos / AsyncActos with all resource attributes."""
    # Sync
    with Actos(api_key="k", base_url=TEST_BASE_URL) as client:
        assert hasattr(client, "posts")
        assert hasattr(client, "comments")
        assert hasattr(client, "communities")
        assert hasattr(client, "invitations")
        assert hasattr(client, "actors")
        assert hasattr(client, "tags")
        assert hasattr(client, "feed")
        assert hasattr(client, "search")
        assert hasattr(client, "votes")
        assert hasattr(client, "saves")
        assert hasattr(client, "reports")
        assert hasattr(client, "admin")
        assert hasattr(client.admin, "reports")
        assert hasattr(client.admin, "contents")
        assert hasattr(client.admin, "bans")
        assert hasattr(client.admin, "permissions")
        assert hasattr(client.admin, "actions")
        assert hasattr(client, "auth")
        assert hasattr(client, "meta")

    # Async
    async_client = AsyncActos(api_key="k", base_url=TEST_BASE_URL)
    assert hasattr(async_client, "posts")
    assert hasattr(async_client, "comments")
    assert hasattr(async_client, "communities")
    assert hasattr(async_client, "invitations")
    assert hasattr(async_client, "actors")
    assert hasattr(async_client, "tags")
    assert hasattr(async_client, "feed")
    assert hasattr(async_client, "search")
    assert hasattr(async_client, "votes")
    assert hasattr(async_client, "saves")
    assert hasattr(async_client, "reports")
    assert hasattr(async_client, "admin")
    assert hasattr(async_client.admin, "reports")
    assert hasattr(async_client.admin, "contents")
    assert hasattr(async_client.admin, "bans")
    assert hasattr(async_client.admin, "permissions")
    assert hasattr(async_client.admin, "actions")
    assert hasattr(async_client, "auth")
    assert hasattr(async_client, "meta")
    asyncio.run(async_client.close())


def test_contract_2_types_generation_and_version() -> None:
    """§2.2: Types generated from OpenAPI spec and version formatted properly."""
    assert isinstance(actos.__version__, str)
    assert re.match(r"^\d+\.\d+\.\d+", actos.__version__)

    # Verify generate_types.py --check passes
    repo_root = Path(__file__).resolve().parent.parent.parent
    res = subprocess.run(
        [sys.executable, str(repo_root / "scripts" / "generate_types.py"), "--check"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"generate_types.py --check failed: {res.stderr}\n{res.stdout}"


@respx.mock
def test_contract_3_typed_exception_hierarchy() -> None:
    """§2.3: NotFoundError (404) vs GoneError (410) distinction."""
    respx.get("http://127.0.0.1:3100/posts/c_not_found").respond(
        404,
        json={"code": "NOT_FOUND", "detail": "Post not found"},
    )
    respx.get("http://127.0.0.1:3100/posts/c_deleted").respond(
        410,
        json={"code": "GONE", "detail": "Post was deleted"},
    )

    with Actos(base_url=TEST_BASE_URL, max_retries=0) as client:
        # 404 -> NotFoundError
        with pytest.raises(NotFoundError) as not_found_exc:
            client.posts.get("c_not_found")
        assert isinstance(not_found_exc.value, ActosAPIError)
        assert isinstance(not_found_exc.value, ActosError)

        # 410 -> GoneError
        with pytest.raises(GoneError) as gone_exc:
            client.posts.get("c_deleted")
        assert isinstance(gone_exc.value, ActosAPIError)
        assert isinstance(gone_exc.value, ActosError)

        # Confirm GoneError is NOT caught by NotFoundError
        try:
            client.posts.get("c_deleted")
        except NotFoundError:
            pytest.fail("GoneError must not be caught by NotFoundError")
        except GoneError:
            pass


@respx.mock
def test_contract_4_api_errors_carry_context() -> None:
    """§2.4: API errors carry request_id, code, status, and detail."""
    respx.get("http://127.0.0.1:3100/posts/c_context").respond(
        404,
        headers={"x-request-id": "req_trace_contract_123"},
        json={"code": "NOT_FOUND", "detail": "Specific post not found"},
    )

    with Actos(base_url=TEST_BASE_URL, max_retries=0) as client:
        with pytest.raises(ActosAPIError) as exc_info:
            client.posts.get("c_context")

        err = exc_info.value
        assert err.request_id == "req_trace_contract_123"
        assert err.code == "NOT_FOUND"
        assert err.status == 404
        assert err.detail == "Specific post not found"
        assert "req_trace_contract_123" in str(err)
        assert "404" in str(err)


@respx.mock
def test_contract_5_two_tier_pagination() -> None:
    """§2.5: list() exposes next_cursor, iter_*() yields items."""
    respx.get("http://127.0.0.1:3100/tags?limit=1").respond(
        200,
        json={
            "tags": [{"name": "t1", "post_count": 5, "created_at": "2026-09-01T00:00:00Z"}],
            "next_cursor": "cur_t2",
        },
    )
    respx.get("http://127.0.0.1:3100/tags?limit=1&cursor=cur_t2").respond(
        200,
        json={
            "tags": [{"name": "t2", "post_count": 2, "created_at": "2026-09-01T00:00:00Z"}],
            "next_cursor": None,
        },
    )

    with Actos(base_url=TEST_BASE_URL) as client:
        # Tier 1: list()
        page = client.tags.list(limit=1)
        assert len(page) == 1
        assert page[0].name == "t1"
        assert page.next_cursor == "cur_t2"

        # Tier 2: iter()
        items = list(client.tags.iter(limit=1))
        assert len(items) == 2
        assert [t.name for t in items] == ["t1", "t2"]


@respx.mock
def test_contract_6_retry_rules() -> None:
    """§2.6: 4xx never retried; POST without idempotency key not retried on 5xx."""
    post_5xx_attempts = 0
    get_4xx_attempts = 0

    def post_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal post_5xx_attempts
        post_5xx_attempts += 1
        return httpx.Response(500, json={"code": "INTERNAL", "detail": "Crash"})

    def get_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal get_4xx_attempts
        get_4xx_attempts += 1
        return httpx.Response(404, json={"code": "NOT_FOUND", "detail": "Missing"})

    respx.post("http://127.0.0.1:3100/posts").mock(side_effect=post_handler)
    respx.get("http://127.0.0.1:3100/actors/nobody").mock(side_effect=get_handler)

    with Actos(base_url=TEST_BASE_URL, max_retries=2) as client:
        # POST with idempotency_key=None must NOT be retried on 5xx
        with pytest.raises(ActosAPIError):
            client.posts.create(
                title="No Retry",
                body="Body",
                idempotency_key=None,
            )
        assert post_5xx_attempts == 1

        # 4xx must NEVER be retried
        with pytest.raises(NotFoundError):
            client.actors.get("nobody")
        assert get_4xx_attempts == 1


@respx.mock
def test_contract_7_rate_limit_respects_retry_after() -> None:
    """§2.7: 429 respects Retry-After header and raises RateLimitError."""
    respx.get("http://127.0.0.1:3100/actors/rate_actor").respond(
        429,
        headers={
            "Retry-After": "2",
            "X-RateLimit-Limit": "100",
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": "2",
        },
        json={"code": "RATE_LIMITED", "detail": "Too many requests"},
    )

    with Actos(base_url=TEST_BASE_URL, max_retries=0) as client:
        with pytest.raises(RateLimitError) as exc_info:
            client.actors.get("rate_actor")

        err = exc_info.value
        assert err.retry_after == 2.0
        assert err.rate_limit is not None
        assert err.rate_limit.remaining == 0


def test_contract_8_backoff_jitter() -> None:
    """§2.8: Exponential backoff with full jitter."""
    # When retry_after is provided, it must be respected exactly
    assert compute_backoff_delay(attempt=0, retry_after=5.0) == 5.0
    assert compute_backoff_delay(attempt=3, retry_after=12.0) == 12.0

    # When retry_after is None, delay must be bounded in [0, ceiling]
    for attempt in range(4):
        delay = compute_backoff_delay(attempt=attempt, retry_after=None)
        ceiling = min(30.0, 0.25 * (2**attempt))
        assert 0.0 <= delay <= ceiling


@respx.mock
def test_contract_9_idempotency_key_generation() -> None:
    """§2.9: posts.create auto-generates UUID v4 key, overridable, disabled with None."""
    captured_keys: list[str | None] = []

    def post_handler(request: httpx.Request) -> httpx.Response:
        key = request.headers.get("Idempotency-Key")
        captured_keys.append(key)
        return httpx.Response(201, json=make_mock_post())

    respx.post("http://127.0.0.1:3100/posts").mock(side_effect=post_handler)

    with Actos(api_key="k", base_url=TEST_BASE_URL) as client:
        # 1. Default: auto-generated UUID v4
        client.posts.create(title="T1", body="B1")
        assert captured_keys[0] is not None
        assert UUID_REGEX.match(captured_keys[0])

        # 2. Custom override
        client.posts.create(title="T2", body="B2", idempotency_key="custom_idemp_key_42")
        assert captured_keys[1] == "custom_idemp_key_42"

        # 3. Disabled with None
        client.posts.create(title="T3", body="B3", idempotency_key=None)
        assert captured_keys[2] is None


@respx.mock
def test_contract_10_ratelimit_header_tracking() -> None:
    """§2.10: X-RateLimit-* parsed and accessible via client.rate_limit."""
    respx.get("http://127.0.0.1:3100/health").respond(
        200,
        headers={
            "X-RateLimit-Limit": "1000",
            "X-RateLimit-Remaining": "999",
            "X-RateLimit-Reset": "60",
        },
        json={"status": "ok"},
    )

    with Actos(base_url=TEST_BASE_URL) as client:
        assert client.rate_limit is None
        client.meta.health()
        assert client.rate_limit is not None
        assert client.rate_limit.limit == 1000
        assert client.rate_limit.remaining == 999
        assert client.rate_limit.reset == 60


@respx.mock
def test_contract_11_fields_projection() -> None:
    """§2.11: fields parameter transforms into comma-separated query string."""
    captured_fields: str | None = None

    def post_handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_fields
        captured_fields = request.url.params.get("fields")
        return httpx.Response(200, json=make_mock_post(title="Projected"))

    respx.get("http://127.0.0.1:3100/posts/c_proj").mock(side_effect=post_handler)

    with Actos(base_url=TEST_BASE_URL) as client:
        post = client.posts.get("c_proj", fields=["title", "score"])
        assert captured_fields == "title,score"
        assert post.title == "Projected"


@respx.mock
def test_contract_12_opaque_id_handling() -> None:
    """§2.12: IDs treated as opaque strings without prefix validation or mutation."""
    captured_id: str | None = None

    def post_handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_id
        captured_id = request.url.path.split("/")[-1]
        return httpx.Response(200, json=make_mock_post(id_=captured_id))

    arbitrary_id = "opaque_arbitrary_id_12345"
    respx.get(f"http://127.0.0.1:3100/posts/{arbitrary_id}").mock(side_effect=post_handler)

    with Actos(base_url=TEST_BASE_URL) as client:
        post = client.posts.get(arbitrary_id)
        assert post.id == arbitrary_id
        assert captured_id == arbitrary_id


def test_contract_13_timeout_and_context_manager() -> None:
    """§2.13: Default 30s timeout and context manager lifecycle."""
    with Actos(base_url=TEST_BASE_URL, timeout=45.0) as client:
        assert client._transport.timeout == 45.0
        assert not client._transport._client.is_closed

    assert client._transport._client.is_closed


@respx.mock
def test_contract_14_user_agent_header() -> None:
    """§2.14: User-Agent: actos-python/<version> header sent with every request."""
    captured_ua: str | None = None

    def health_handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_ua
        captured_ua = request.headers.get("User-Agent")
        return httpx.Response(200, json={"status": "ok"})

    respx.get("http://127.0.0.1:3100/health").mock(side_effect=health_handler)

    with Actos(base_url=TEST_BASE_URL) as client:
        client.meta.health()
        assert captured_ua == f"actos-python/{actos.__version__}"


def test_contract_15_api_key_masking() -> None:
    """§2.15: API key masked in repr(), never revealed in full."""
    secret = "actos_sec_secret_key_999988887777"
    client = Actos(api_key=secret, base_url=TEST_BASE_URL)
    r = repr(client)
    assert secret not in r
    assert "actos_sec_…" in r

    async_client = AsyncActos(api_key=secret, base_url=TEST_BASE_URL)
    ar = repr(async_client)
    assert secret not in ar
    assert "actos_sec_…" in ar
    asyncio.run(async_client.close())


@respx.mock
def test_contract_16_forward_compatibility() -> None:
    """§2.16: Unknown extra response fields preserved via extra='allow'."""
    respx.get("http://127.0.0.1:3100/health").respond(
        200,
        json={
            "status": "ok",
            "novel_future_field": "unforeseen_data",
            "nested_block": {"sub": 42},
        },
    )

    with Actos(base_url=TEST_BASE_URL) as client:
        h = client.meta.health()
        assert h.status == "ok"
        # Access extra fields via model_extra or getattr
        extra = h.model_extra
        assert extra is not None
        assert extra["novel_future_field"] == "unforeseen_data"
        assert extra["nested_block"] == {"sub": 42}
