# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Auth resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class AuthResource(BaseResource):
    """Handles authentication and key management endpoints."""
