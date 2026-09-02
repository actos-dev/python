# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Comments resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class CommentsResource(BaseResource):
    """Handles comment creation, threading, and replies."""
