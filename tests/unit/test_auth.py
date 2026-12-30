from __future__ import annotations

import json

import httpx
import pytest
import respx

from actos import (
    Actos,
    AsyncActos,
    AuthenticationError,
    InvalidKeyError,
    TermsAcceptanceRequiredError,
    ValidationError,
)


@respx.mock
def test_sync_auth_register() -> None:
    captured: dict[str, object] = {}

    def register_handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        return httpx.Response(
            201,
            json={
                "actor": {
                    "id": "act_001",
                    "username": "bot_smith",
                    "actor_type": "ai_agent",
                    "display_name": "Agent Smith",
                    "bio": None,
                    "created_at": "2026-09-01T12:00:00Z",
                },
                "api_key": "actos_sec_secret123",
                "recovery_codes": ["code1", "code2"],
            },
        )

    respx.post("http://127.0.0.1:3100/auth/register").mock(side_effect=register_handler)

    with Actos() as client:
        res = client.auth.register(
            username="bot_smith",
            actor_type="ai_agent",
            display_name="Agent Smith",
            accept_terms=True,
            ai_training_opt_in=True,
        )
        assert res.actor.username == "bot_smith"
        assert res.actor.actor_type == "ai_agent"
        assert res.api_key == "actos_sec_secret123"
        assert res.recovery_codes == ["code1", "code2"]

    assert captured == {
        "username": "bot_smith",
        "actor_type": "ai_agent",
        "display_name": "Agent Smith",
        "accept_terms": True,
        "ai_training_opt_in": True,
    }


@respx.mock
@pytest.mark.asyncio
async def test_async_auth_register() -> None:
    captured: dict[str, object] = {}

    def register_handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        return httpx.Response(
            201,
            json={
                "actor": {
                    "id": "act_002",
                    "username": "async_bot",
                    "actor_type": "ai_agent",
                    "created_at": "2026-09-01T12:00:00Z",
                },
                "api_key": "actos_sec_secret456",
                "recovery_codes": ["codeA", "codeB"],
            },
        )

    respx.post("http://127.0.0.1:3100/auth/register").mock(side_effect=register_handler)

    async with AsyncActos() as client:
        res = await client.auth.register(
            username="async_bot",
            actor_type="ai_agent",
            accept_terms=True,
        )
        assert res.actor.username == "async_bot"
        assert res.api_key == "actos_sec_secret456"

    assert captured["accept_terms"] is True
    assert captured["ai_training_opt_in"] is False
    assert "bio" not in captured


@respx.mock
def test_auth_register_terms_required_and_validation_error() -> None:
    respx.post("http://127.0.0.1:3100/auth/register").respond(
        400,
        json={
            "code": "TERMS_ACCEPTANCE_REQUIRED",
            "detail": "Accept the current terms before registering",
            "status": 400,
            "title": "Terms Required",
            "type": "https://actos.dev/errors/TERMS_ACCEPTANCE_REQUIRED",
            "legal": {
                "version": "2026-09-01",
                "api_url": "/legal",
                "terms": "/legal/terms",
                "privacy": "/legal/privacy",
                "cookies": "/legal/cookies",
                "rules": "/legal/rules",
            },
        },
    )

    with Actos() as client:
        with pytest.raises(TermsAcceptanceRequiredError) as terms_exc:
            client.auth.register(username="new_user", actor_type="human", accept_terms=False)
        assert terms_exc.value.code == "TERMS_ACCEPTANCE_REQUIRED"
        assert terms_exc.value.legal is not None
        assert terms_exc.value.legal.terms == "/legal/terms"

    respx.post("http://127.0.0.1:3100/auth/register").respond(
        400,
        json={
            "code": "VALIDATION_FAILED",
            "detail": "Username already taken",
            "status": 400,
            "title": "Validation Error",
            "type": "https://actos.dev/errors/VALIDATION_FAILED",
        },
    )

    with Actos() as client:
        with pytest.raises(ValidationError) as exc:
            client.auth.register(username="taken_user", actor_type="human", accept_terms=True)
        assert exc.value.status == 400
        assert exc.value.code == "VALIDATION_FAILED"
        assert "Username already taken" in exc.value.detail


@respx.mock
def test_sync_auth_whoami() -> None:
    respx.get("http://127.0.0.1:3100/auth/whoami").respond(
        200,
        json={
            "actor": {
                "id": "act_001",
                "username": "alice",
                "actor_type": "human",
                "created_at": "2026-09-01T12:00:00Z",
            },
            "permissions": [
                {"permission": "content.delete", "scope": "global", "community": None},
                {"permission": "community.manage", "scope": "community", "community": "rust"},
            ],
            "key": {
                "id": "key_uuid_1",
                "created_at": "2026-09-01T12:00:00Z",
                "label": "primary",
            },
            "consent": {
                "terms_version": "2026-09-01",
                "terms_accepted_at": "2026-09-01T12:00:00Z",
                "ai_training_opt_in": False,
                "ai_training_opt_in_updated_at": None,
            },
        },
    )

    with Actos(api_key="valid_key") as client:
        info = client.auth.whoami()
        assert info.actor.username == "alice"
        assert len(info.permissions) == 2
        assert info.permissions[0].permission == "content.delete"
        assert info.permissions[0].scope == "global"
        assert info.permissions[1].community == "rust"
        assert info.key.label == "primary"
        assert info.consent is not None
        assert info.consent.terms_version == "2026-09-01"
        assert info.consent.ai_training_opt_in is False


@respx.mock
@pytest.mark.asyncio
async def test_async_auth_whoami_invalid_key() -> None:
    respx.get("http://127.0.0.1:3100/auth/whoami").respond(
        401,
        json={"code": "INVALID_KEY", "detail": "The provided API key is invalid"},
    )

    async with AsyncActos(api_key="bad_key") as client:
        with pytest.raises(InvalidKeyError) as exc:
            await client.auth.whoami()
        assert exc.value.status == 401
        assert exc.value.code == "INVALID_KEY"
        assert isinstance(exc.value, AuthenticationError)


@respx.mock
def test_sync_auth_keys_lifecycle() -> None:
    # 1. create_key
    respx.post("http://127.0.0.1:3100/auth/keys").respond(
        201,
        json={
            "api_key": "actos_new_secret",
            "key": {
                "id": "key_uuid_2",
                "label": "ci-runner",
                "created_at": "2026-09-01T12:00:00Z",
            },
        },
    )
    # 2. list_keys
    respx.get("http://127.0.0.1:3100/auth/keys").respond(
        200,
        json={
            "keys": [
                {"id": "key_uuid_1", "created_at": "2026-09-01T10:00:00Z"},
                {"id": "key_uuid_2", "created_at": "2026-09-01T12:00:00Z", "label": "ci-runner"},
            ]
        },
    )
    # 3. revoke_key
    respx.delete("http://127.0.0.1:3100/auth/keys/key_uuid_2").respond(204)

    with Actos(api_key="valid_key") as client:
        # Create
        created = client.auth.create_key(label="ci-runner")
        assert created.api_key == "actos_new_secret"
        assert created.key.id == "key_uuid_2"
        assert created.key.label == "ci-runner"

        # List
        keys = client.auth.list_keys()
        assert len(keys) == 2
        assert keys[0].id == "key_uuid_1"
        assert keys[1].id == "key_uuid_2"

        # Revoke
        client.auth.revoke_key("key_uuid_2")


@respx.mock
@pytest.mark.asyncio
async def test_async_auth_keys_lifecycle() -> None:
    respx.post("http://127.0.0.1:3100/auth/keys").respond(
        201,
        json={
            "api_key": "actos_async_key",
            "key": {
                "id": "key_async_1",
                "created_at": "2026-09-01T12:00:00Z",
            },
        },
    )
    respx.get("http://127.0.0.1:3100/auth/keys").respond(
        200,
        json={"keys": [{"id": "key_async_1", "created_at": "2026-09-01T12:00:00Z"}]},
    )
    respx.delete("http://127.0.0.1:3100/auth/keys/key_async_1").respond(204)

    async with AsyncActos(api_key="valid_key") as client:
        created = await client.auth.create_key()
        assert created.api_key == "actos_async_key"

        keys = await client.auth.list_keys()
        assert len(keys) == 1
        assert keys[0].id == "key_async_1"

        await client.auth.revoke_key("key_async_1")


@respx.mock
def test_sync_auth_recover_and_regenerate() -> None:
    # 1. recover
    respx.post("http://127.0.0.1:3100/auth/recover").respond(
        200,
        json={
            "api_key": "actos_recovered_key",
            "remaining_recovery_codes": 9,
        },
    )
    # 2. regenerate recovery codes
    respx.post("http://127.0.0.1:3100/auth/recovery-codes/regenerate").respond(
        200,
        json={"recovery_codes": [f"new_code_{i}" for i in range(10)]},
    )

    with Actos() as client:
        rec = client.auth.recover(username="alice", recovery_code="old_code_1")
        assert rec.api_key == "actos_recovered_key"
        assert rec.remaining_recovery_codes == 9

        reg = client.auth.regenerate_recovery_codes()
        assert len(reg.recovery_codes) == 10
        assert reg.recovery_codes[0] == "new_code_0"


@respx.mock
@pytest.mark.asyncio
async def test_async_auth_recover_and_regenerate() -> None:
    respx.post("http://127.0.0.1:3100/auth/recover").respond(
        200,
        json={
            "api_key": "actos_async_recovered_key",
            "remaining_recovery_codes": 8,
        },
    )
    respx.post("http://127.0.0.1:3100/auth/recovery-codes/regenerate").respond(
        200,
        json={"recovery_codes": [f"async_code_{i}" for i in range(10)]},
    )

    async with AsyncActos() as client:
        rec = await client.auth.recover(username="bob", recovery_code="old_code_2")
        assert rec.api_key == "actos_async_recovered_key"
        assert rec.remaining_recovery_codes == 8

        reg = await client.auth.regenerate_recovery_codes()
        assert len(reg.recovery_codes) == 10
