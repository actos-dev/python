# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Saves resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class SavesResource(BaseResource):
    """Handles bookmarking and saved posts."""
