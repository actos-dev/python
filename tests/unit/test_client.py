from __future__ import annotations

import pytest
import respx

from actos import Actos, AsyncActos
from actos.client import mask_api_key


def test_mask_api_key() -> None:
    assert mask_api_key(None) is None
    assert mask_api_key("") is None
    assert mask_api_key("short") == "sh…"
    assert mask_api_key("12345678") == "12…"
    assert mask_api_key("actos_1234567890abcdef") == "actos_1234…"


def test_client_init_and_env_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ACTOS_API_KEY", "env_secret_key_123")
    monkeypatch.setenv("ACTOS_BASE_URL", "http://env-backend.com:8080/")

    client = Actos()
    assert client.api_key == "env_secret_key_123"
    assert client.base_url == "http://env-backend.com:8080"
    client.close()

    async_client = AsyncActos()
    assert async_client.api_key == "env_secret_key_123"
    assert async_client.base_url == "http://env-backend.com:8080"


def test_client_repr_masking() -> None:
    sync_client = Actos(api_key="actos_secret_key_abc", base_url="http://127.0.0.1:3100")
    rep = repr(sync_client)
    assert "actos_secr…" in rep
    assert "actos_secret_key_abc" not in rep
    assert "http://127.0.0.1:3100" in rep
    sync_client.close()

    async_client = AsyncActos(api_key="actos_secret_key_abc", base_url="http://127.0.0.1:3100")
    async_rep = repr(async_client)
    assert "actos_secr…" in async_rep
    assert "actos_secret_key_abc" not in async_rep
    assert "http://127.0.0.1:3100" in async_rep

    none_client = Actos(api_key=None)
    assert "api_key=None" in repr(none_client)
    none_client.close()


def test_resource_attributes_wired() -> None:
    client = Actos()
    expected_resources = [
        "auth",
        "actors",
        "posts",
        "comments",
        "communities",
        "invitations",
        "tags",
        "feed",
        "search",
        "votes",
        "saves",
        "reports",
        "admin",
        "legal",
        "meta",
    ]
    for res_name in expected_resources:
        assert hasattr(client, res_name)
    client.close()

    async_client = AsyncActos()
    for res_name in expected_resources:
        assert hasattr(async_client, res_name)


@respx.mock
def test_sync_client_context_and_request() -> None:
    route = respx.get("http://127.0.0.1:3100/health").respond(
        200,
        json={"status": "ok"},
        headers={
            "X-RateLimit-Limit": "100",
            "X-RateLimit-Remaining": "99",
            "X-RateLimit-Reset": "1725321600",
        },
    )

    with Actos(base_url="http://127.0.0.1:3100") as client:
        assert client.rate_limit is None
        resp = client.request("GET", "/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}
        assert route.call_count == 1
        assert client.rate_limit is not None
        assert client.rate_limit.limit == 100
        assert client.rate_limit.remaining == 99


@respx.mock
@pytest.mark.asyncio
async def test_async_client_context_and_request() -> None:
    route = respx.get("http://127.0.0.1:3100/health").respond(
        200,
        json={"status": "ok"},
        headers={
            "X-RateLimit-Limit": "100",
            "X-RateLimit-Remaining": "98",
            "X-RateLimit-Reset": "1725321600",
        },
    )

    async with AsyncActos(base_url="http://127.0.0.1:3100") as client:
        assert client.rate_limit is None
        resp = await client.request("GET", "/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}
        assert route.call_count == 1
        assert client.rate_limit is not None
        assert client.rate_limit.remaining == 98
