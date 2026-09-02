# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Admin resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class AdminResource(BaseResource):
    """Handles administrator and moderation operations."""
