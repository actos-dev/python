# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Meta resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class MetaResource(BaseResource):
    """Handles platform metadata and health check endpoints."""
