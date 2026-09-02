# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Search resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class SearchResource(BaseResource):
    """Handles content and tag search endpoints."""
