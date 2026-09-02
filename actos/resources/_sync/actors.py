# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Actors resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class ActorsResource(BaseResource):
    """Handles actor profiles, directories, and statistics."""
