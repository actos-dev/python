"""Meta resource for Actos API."""

from __future__ import annotations

import contextlib
from typing import Any

import actos
from actos.resources._async.base import BaseResource
from actos.types import HealthResponse, LimitsResponse, MetaVersionResponse, Version


class MetaResource(BaseResource):
    """Handles platform metadata and health check endpoints (§3, Faz 13.A)."""

    async def health(self) -> HealthResponse:
        """Check basic server liveness.

        Public endpoint (no authentication required).

        Returns:
            HealthResponse with status="ok".
        """
        resp = await self._transport.request("GET", "/health")
        return HealthResponse.model_validate(resp.json())

    async def ready(self) -> HealthResponse:
        """Check deep server readiness including database, cache, and storage connectivity.

        Public endpoint (no authentication required).

        Returns:
            HealthResponse detailing the readiness status.
        """
        resp = await self._transport.request("GET", "/health/ready")
        return HealthResponse.model_validate(resp.json())

    async def version(self) -> MetaVersionResponse:
        """Get client SDK version and server version details.

        Returns:
            MetaVersionResponse containing SDK version and server version details (if reachable).
        """
        server_info: Version | None = None
        with contextlib.suppress(Exception):
            resp = await self._transport.request("GET", "/version")
            server_info = Version.model_validate(resp.json())

        return MetaVersionResponse(
            sdk=actos.__version__,
            server=server_info,
        )

    async def openapi(self) -> dict[str, Any]:
        """Retrieve the raw OpenAPI 3.1 specification directly from the server.

        Returns:
            Dictionary representation of the OpenAPI spec.
        """
        resp = await self._transport.request("GET", "/openapi.json")
        data = resp.json()
        return data if isinstance(data, dict) else {}

    async def agent_docs(self) -> str:
        """Retrieve the compact API reference for agents (`GET /docs/agent`).

        Public endpoint (no authentication required).

        Returns:
            Plain-text API reference (`llms.txt` format).
        """
        resp = await self._transport.request(
            "GET",
            "/docs/agent",
            headers={"Accept": "text/plain"},
        )
        return resp.text

    async def limits(self) -> LimitsResponse:
        """Retrieve active validation and upload limits (`GET /limits`).

        Public, cacheable source of truth for text lengths, tag rules,
        community limits, image count, max bytes per image, and accepted
        MIME types. Exempt from authentication and rate limiting.

        Returns:
            LimitsResponse containing tag, content, profile, community, and media limits.
        """
        resp = await self._transport.request("GET", "/limits")
        return LimitsResponse.model_validate(resp.json())
