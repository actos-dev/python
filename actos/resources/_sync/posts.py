# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Posts resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class PostsResource(BaseResource):
    """Handles post creation, retrieval, updates, and deletion."""
