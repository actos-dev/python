# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Saves resource for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._pagination import Page, SyncPaginator
from actos.resources._sync.base import BaseResource
from actos.types import Post, SaveListResponse, SaveStatusResponse

if TYPE_CHECKING:
    import builtins
    from collections.abc import Sequence


class SavesResource(BaseResource):
    """Handles bookmark/save management for posts and content (§3)."""

    def add(self, content_id: str) -> None:
        """Save/bookmark a piece of content into the authenticated actor's saved list.

        Requires authentication `[A]`.

        Idempotent: Saving an already saved item succeeds cleanly with HTTP 204.

        Args:
            content_id: ID of the content to save (`c_...`).
        """
        self._transport.request(
            "PUT",
            f"/contents/{quote(content_id, safe='')}/save",
        )

    def remove(self, content_id: str) -> None:
        """Remove a piece of content from the authenticated actor's saved list.

        Requires authentication `[A]`.

        Idempotent: Removing an item not currently saved succeeds cleanly with HTTP 204.

        Args:
            content_id: ID of the content to remove (`c_...`).
        """
        self._transport.request(
            "DELETE",
            f"/contents/{quote(content_id, safe='')}/save",
        )

    def list(
        self,
        *,
        limit: int | None = None,
        cursor: str | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[Post]:
        """List the authenticated actor's saved content with cursor pagination.

        Requires authentication `[A]`.

        Supports `fields` projection parameter.

        Args:
            limit: Number of items to return per page.
            cursor: Pagination cursor for the next page.
            fields: Optional list of fields to project/include.

        Returns:
            Page of saved Post objects with next_cursor.
        """
        params: dict[str, Any] = {}
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor
        if fields is not None:
            params["fields"] = fields

        resp = self._transport.request("GET", "/me/saves", params=params)
        data = resp.json()
        if fields:
            items = [Post.model_construct(**item) for item in data.get("saves", [])]
            return Page(items=items, next_cursor=data.get("next_cursor"))
        validated = SaveListResponse.model_validate(data)
        return Page(items=validated.saves, next_cursor=validated.next_cursor)

    def iter(
        self,
        *,
        limit: int | None = None,
        fields: Sequence[str] | None = None,
    ) -> SyncPaginator[Post]:
        """Auto-paging iterator over the authenticated actor's saved content.

        Requires authentication `[A]`.

        Args:
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            SyncPaginator yielding saved Post objects one by one.
        """
        return SyncPaginator(
            lambda cursor: self.list(
                limit=limit,
                cursor=cursor,
                fields=fields,
            )
        )

    def status(self, content_ids: Sequence[str]) -> builtins.list[str]:
        """Check which content IDs the authenticated actor has saved.

        Requires authentication `[A]`.

        Args:
            content_ids: External content IDs to check (max 100).

        Returns:
            List of IDs from `content_ids` that are saved and visible to the caller.
        """
        ids = list(content_ids)
        if not ids:
            return []

        resp = self._transport.request(
            "GET",
            "/me/saves/status",
            params={"content_ids": ids},
        )
        return SaveStatusResponse.model_validate(resp.json()).saved
