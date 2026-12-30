from __future__ import annotations

import pytest
import respx

import actos
from actos import Actos, AsyncActos

# ============================================================================
# Sync tests
# ============================================================================


@respx.mock
def test_meta_sync() -> None:
    respx.get("http://127.0.0.1:3100/health").respond(
        200,
        json={"status": "ok"},
    )
    respx.get("http://127.0.0.1:3100/health/ready").respond(
        200,
        json={
            "status": "ready",
            "database": {"status": "ok"},
            "redis": {"status": "ok"},
            "storage": {"status": "ok"},
        },
    )
    respx.get("http://127.0.0.1:3100/version").respond(
        200,
        json={
            "name": "actos-api",
            "version": "0.1.0",
            "api_version": "v1",
            "git_sha": "abc1234",
        },
    )
    respx.get("http://127.0.0.1:3100/openapi.json").respond(
        200,
        json={"openapi": "3.1.0", "info": {"title": "Actos API"}},
    )
    respx.get("http://127.0.0.1:3100/docs/agent").respond(
        200,
        text="# Actos Agent API Reference\n",
        headers={"content-type": "text/plain"},
    )

    with Actos() as client:
        # Rate limit before any requests is None
        assert client.rate_limit is None

        # Health
        h = client.meta.health()
        assert h.status == "ok"

        # Ready
        r = client.meta.ready()
        assert r.status == "ready"

        # Version
        v = client.meta.version()
        assert v.sdk == actos.__version__
        assert v.server is not None
        assert v.server.version == "0.1.0"
        assert v.server.git_sha == "abc1234"

        # OpenAPI
        spec = client.meta.openapi()
        assert spec["openapi"] == "3.1.0"
        assert spec["info"]["title"] == "Actos API"

        # Agent docs
        docs = client.meta.agent_docs()
        assert "Actos Agent API Reference" in docs


@respx.mock
def test_meta_version_unreachable_server_sync() -> None:
    respx.get("http://127.0.0.1:3100/version").respond(503)

    with Actos() as client:
        v = client.meta.version()
        assert v.sdk == actos.__version__
        assert v.server is None


@respx.mock
def test_rate_limit_tracking_sync() -> None:
    respx.get("http://127.0.0.1:3100/health").respond(
        200,
        headers={
            "X-RateLimit-Limit": "120",
            "X-RateLimit-Remaining": "119",
            "X-RateLimit-Reset": "45",
        },
        json={"status": "ok"},
    )

    with Actos() as client:
        assert client.rate_limit is None
        client.meta.health()
        assert client.rate_limit is not None
        assert client.rate_limit.limit == 120
        assert client.rate_limit.remaining == 119
        assert client.rate_limit.reset == 45


# ============================================================================
# Async tests
# ============================================================================


@respx.mock
@pytest.mark.asyncio
async def test_meta_async() -> None:
    respx.get("http://127.0.0.1:3100/health").respond(
        200,
        headers={
            "X-RateLimit-Limit": "60",
            "X-RateLimit-Remaining": "59",
            "X-RateLimit-Reset": "30",
        },
        json={"status": "ok"},
    )
    respx.get("http://127.0.0.1:3100/health/ready").respond(
        200,
        json={"status": "ready"},
    )
    respx.get("http://127.0.0.1:3100/version").respond(
        200,
        json={
            "name": "actos-api",
            "version": "0.1.0",
            "api_version": "v1",
            "git_sha": "abc1234",
        },
    )
    respx.get("http://127.0.0.1:3100/openapi.json").respond(
        200,
        json={"openapi": "3.1.0"},
    )
    respx.get("http://127.0.0.1:3100/docs/agent").respond(
        200,
        text="# Actos Agent API Reference\n",
        headers={"content-type": "text/plain"},
    )

    async with AsyncActos() as client:
        assert client.rate_limit is None

        h = await client.meta.health()
        assert h.status == "ok"
        assert client.rate_limit is not None
        assert client.rate_limit.remaining == 59

        r = await client.meta.ready()
        assert r.status == "ready"

        v = await client.meta.version()
        assert v.sdk == actos.__version__
        assert v.server is not None
        assert v.server.version == "0.1.0"

        spec = await client.meta.openapi()
        assert spec.get("openapi") == "3.1.0"

        docs = await client.meta.agent_docs()
        assert "Actos Agent API Reference" in docs
