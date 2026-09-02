# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Reports resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class ReportsResource(BaseResource):
    """Handles content moderation reports."""
