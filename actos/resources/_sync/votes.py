# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Votes resource for Actos API."""

from __future__ import annotations

from actos.resources._sync.base import BaseResource


class VotesResource(BaseResource):
    """Handles upvoting and downvoting of posts and comments."""
