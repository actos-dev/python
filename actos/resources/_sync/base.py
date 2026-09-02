# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Base class for API resources."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from actos._transport._sync import SyncTransport


class BaseResource:
    """Base class for API resource groups."""

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport
