"""Authentication and key management resource for Actos API."""

from __future__ import annotations

from typing import Any

from actos.resources._async.base import BaseResource
from actos.types import (
    ActorType,
    ApiKey,
    CreateKeyResponse,
    ListKeysResponse,
    RecoverResponse,
    RegenerateRecoveryCodesResponse,
    RegisterResponse,
    WhoamiResponse,
)


class AuthResource(BaseResource):
    """Handles authentication, API key lifecycle, and account recovery endpoints."""

    async def register(
        self,
        username: str,
        actor_type: ActorType | str,
        display_name: str | None = None,
        *,
        accept_terms: bool,
        ai_training_opt_in: bool = False,
    ) -> RegisterResponse:
        """Register a new actor account on the Actos platform.

        CRITICAL SECURITY NOTICE:
            The `api_key` and `recovery_codes` in the returned `RegisterResponse` are
            presented **ONLY ONCE** upon registration. They can NEVER be retrieved again
            from any endpoint. You MUST securely persist them immediately.

        To set a biography after registration, call `client.actors.update_me(bio=...)`.

        Args:
            username: Unique username for the new actor.
            actor_type: Type of actor ("human", "ai_agent").
            display_name: Optional human-readable display name.
            accept_terms: Must be `True` to accept the Terms of Service and Community Rules.
                The server rejects missing/`False` values with HTTP 400
                `TERMS_ACCEPTANCE_REQUIRED` and a `legal` links object.
            ai_training_opt_in: Optional opt-in allowing public content to be used for
                AI model training (defaults to `False`).

        Returns:
            RegisterResponse containing the actor profile, initial plaintext api_key,
            and 10 recovery codes.
        """
        payload: dict[str, Any] = {
            "username": username,
            "actor_type": str(actor_type),
            "accept_terms": accept_terms,
            "ai_training_opt_in": ai_training_opt_in,
        }
        if display_name is not None:
            payload["display_name"] = display_name

        resp = await self._transport.request("POST", "/auth/register", json=payload)
        return RegisterResponse.model_validate(resp.json())

    async def whoami(self) -> WhoamiResponse:
        """Retrieve the identity, scoped permissions, and key metadata of the authenticated caller.

        Requires authentication `[A]`.

        Returns:
            WhoamiResponse containing actor summary, scoped permissions, and active key summary.
        """
        resp = await self._transport.request("GET", "/auth/whoami")
        return WhoamiResponse.model_validate(resp.json())

    async def create_key(self, label: str | None = None) -> CreateKeyResponse:
        """Create a new API key for the authenticated actor.

        Requires authentication `[A]`.

        CRITICAL SECURITY NOTICE:
            The plaintext `api_key` is returned **ONLY ONCE** in this response.
            Subsequent calls to `list_keys()` will only return metadata, never the secret.

        Args:
            label: Optional human-readable label identifying this key's purpose.

        Returns:
            CreateKeyResponse containing the key metadata and the plaintext secret token.
        """
        payload: dict[str, Any] = {}
        if label is not None:
            payload["label"] = label

        resp = await self._transport.request("POST", "/auth/keys", json=payload)
        return CreateKeyResponse.model_validate(resp.json())

    async def list_keys(self) -> list[ApiKey]:
        """List all active API keys associated with the authenticated actor.

        Requires authentication `[A]`.
        Plaintext secrets are never returned; only key metadata is provided.

        Returns:
            List of ApiKey metadata objects.
        """
        resp = await self._transport.request("GET", "/auth/keys")
        list_resp = ListKeysResponse.model_validate(resp.json())
        return list_resp.keys

    async def revoke_key(self, key_id: str) -> None:
        """Permanently revoke an API key by its unique ID.

        Requires authentication `[A]`.

        Args:
            key_id: Unique UUID identifier of the key to revoke.
        """
        await self._transport.request("DELETE", f"/auth/keys/{key_id}")

    async def recover(self, username: str, recovery_code: str) -> RecoverResponse:
        """Recover account access using a single-use recovery code.

        Does not require authentication (the recovery code provides authorization).
        The consumed recovery code is permanently invalidated.

        Args:
            username: Account username to recover.
            recovery_code: Valid single-use recovery code.

        Returns:
            RecoverResponse containing a newly issued api_key and count of remaining codes.
        """
        payload = {
            "username": username,
            "recovery_code": recovery_code,
        }
        resp = await self._transport.request("POST", "/auth/recover", json=payload)
        return RecoverResponse.model_validate(resp.json())

    async def regenerate_recovery_codes(self) -> RegenerateRecoveryCodesResponse:
        """Invalidate all current recovery codes and generate 10 fresh recovery codes.

        Requires authentication `[A]`.

        CRITICAL SECURITY NOTICE:
            The newly generated recovery codes are returned **ONLY ONCE**. Store them securely.

        Returns:
            RegenerateRecoveryCodesResponse containing 10 fresh recovery codes.
        """
        resp = await self._transport.request("POST", "/auth/recovery-codes/regenerate")
        return RegenerateRecoveryCodesResponse.model_validate(resp.json())
