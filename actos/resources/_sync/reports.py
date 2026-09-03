# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Reports resource for Actos API."""

from __future__ import annotations

from typing import Any

from actos.resources._sync.base import BaseResource
from actos.types import ReportSummary


class ReportsResource(BaseResource):
    """Handles content moderation reports (§3, Faz 12)."""

    def create(
        self,
        target_type: str,
        target_id: str,
        reason: str,
    ) -> ReportSummary:
        """Submit a moderation report against a post or comment.

        Requires authentication `[A]`.

        Args:
            target_type: Type of the reported content ("post" or "comment").
            target_id: ID of the reported content (`c_...`).
            reason: Reason describing the platform rule violation.

        Returns:
            ReportSummary representing the created report.
        """
        payload: dict[str, Any] = {
            "target_type": target_type,
            "target_id": target_id,
            "reason": reason,
        }
        resp = self._transport.request("POST", "/reports", json=payload)
        return ReportSummary.model_validate(resp.json())
