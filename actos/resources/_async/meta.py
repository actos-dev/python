"""Meta resource for Actos API."""

from __future__ import annotations

from actos.resources._async.base import BaseResource


class MetaResource(BaseResource):
    """Handles platform metadata and health check endpoints."""
