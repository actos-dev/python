# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Search resource for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from actos._pagination import Page, SyncPaginator
from actos.resources._sync.base import BaseResource
from actos.types import ContentSearchResponse, Post

if TYPE_CHECKING:
    from collections.abc import Sequence


class SearchResource(BaseResource):
    """Full-text search across posts, comments, and actors (§3)."""

    def __call__(
        self,
        q: str,
        *,
        type: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[Post]:
        """Perform full-text search with cursor pagination and optional field projection.

        Can be called directly on `client.search(...)` or via `client.search.query(...)`.

        Args:
            q: Search query string.
            type: Target content type ("post", "comment", or "actor"). Defaults to "post".
            limit: Number of items per page.
            cursor: Pagination cursor for subsequent pages.
            fields: Optional list of fields to project/include on each result item.

        Returns:
            Page of Post objects with next_cursor.
        """
        params: dict[str, Any] = {
            "q": q,
            "type": type if type is not None else "post",
        }
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor
        if fields is not None:
            params["fields"] = fields

        resp = self._transport.request("GET", "/search", params=params)
        data = resp.json()
        if fields:
            items = [Post.model_construct(**item) for item in data.get("results", [])]
            return Page(items=items, next_cursor=data.get("next_cursor"))
        validated = ContentSearchResponse.model_validate(data)
        return Page(items=validated.results, next_cursor=validated.next_cursor)

    query = __call__

    def iter(
        self,
        q: str,
        *,
        type: str | None = None,
        limit: int | None = None,
        fields: Sequence[str] | None = None,
    ) -> SyncPaginator[Post]:
        """Auto-paging iterator over search results.

        Args:
            q: Search query string.
            type: Target content type ("post", "comment", or "actor"). Defaults to "post".
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            SyncPaginator yielding Post objects one by one.
        """
        return SyncPaginator(
            lambda cursor: self(
                q,
                type=type,
                limit=limit,
                cursor=cursor,
                fields=fields,
            )
        )
