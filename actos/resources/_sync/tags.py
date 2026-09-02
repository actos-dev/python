# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Tags resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class TagsResource(BaseResource):
    """Handles tag listing, search, and tagged posts."""
