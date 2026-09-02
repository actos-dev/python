# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Feed resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class FeedResource(BaseResource):
    """Handles global and personalized timeline feeds."""
