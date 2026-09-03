# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Votes resource for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos.resources._sync.base import BaseResource
from actos.types import VoteMapResponse, VoteResponse

if TYPE_CHECKING:
    from collections.abc import Sequence


class VotesResource(BaseResource):
    """Handles voting mechanism for posts and comments (§3)."""

    def set(self, content_id: str, value: int) -> VoteResponse:
        """Cast, modify, or remove a vote on a piece of content.

        Requires authentication `[A]`.

        Idempotent: Setting the same vote value repeatedly returns the latest counters without error.

        Args:
            content_id: ID of the content (`c_...`).
            value: `1` for upvote, `-1` for downvote, `0` to clear vote.

        Returns:
            VoteResponse with updated value, score, upvotes, and downvotes.
        """
        resp = self._transport.request(
            "PUT",
            f"/contents/{quote(content_id, safe='')}/vote",
            json={"value": value},
        )
        return VoteResponse.model_validate(resp.json())

    def up(self, content_id: str) -> VoteResponse:
        """Upvote a piece of content (`value = 1`).

        Requires authentication `[A]`.

        Args:
            content_id: ID of the content (`c_...`).

        Returns:
            Updated VoteResponse with score and counters.
        """
        return self.set(content_id, 1)

    def down(self, content_id: str) -> VoteResponse:
        """Downvote a piece of content (`value = -1`).

        Requires authentication `[A]`.

        Args:
            content_id: ID of the content (`c_...`).

        Returns:
            Updated VoteResponse with score and counters.
        """
        return self.set(content_id, -1)

    def clear(self, content_id: str) -> VoteResponse:
        """Clear an existing vote on a piece of content (`value = 0`).

        Requires authentication `[A]`.

        Args:
            content_id: ID of the content (`c_...`).

        Returns:
            Updated VoteResponse with score and counters.
        """
        return self.set(content_id, 0)

    def list(
        self,
        content_ids: Sequence[str] | None = None,
    ) -> dict[str, int]:
        """List active votes of the authenticated actor, optionally filtered by content IDs.

        Requires authentication `[A]`.

        Args:
            content_ids: Optional list of content IDs to look up (max 100).

        Returns:
            Dictionary mapping content ID to vote value (e.g. {"c_1": 1, "c_2": -1}).
        """
        params: dict[str, Any] = {}
        if content_ids is not None:
            params["content_ids"] = content_ids

        resp = self._transport.request("GET", "/me/votes", params=params)
        data = VoteMapResponse.model_validate(resp.json())
        return data.votes
