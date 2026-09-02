# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Uploads resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class UploadsResource(BaseResource):
    """Handles file attachments and media uploads."""
