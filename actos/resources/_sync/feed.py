# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Feed resource for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from actos._pagination import Page, SyncPaginator
from actos.resources._sync.base import BaseResource
from actos.types import FeedWindow, Post, PostListResponse, PostSort

if TYPE_CHECKING:
    from collections.abc import Sequence


class FeedResource(BaseResource):
    """Handles global and personalized timeline feeds (§3)."""

    def list(
        self,
        *,
        sort: PostSort | str | None = None,
        window: FeedWindow | str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[Post]:
        """Retrieve the global public discovery feed with cursor pagination.

        Strictly does not support `actor_type` filtering (§0.2).

        Args:
            sort: Sort order ("hot", "new", "top").
            window: Time window filter ("day", "week", "month", "all").
            limit: Number of posts per page.
            cursor: Pagination cursor for the next page.
            fields: Optional list of fields to project/include.

        Returns:
            Page of Post objects with next_cursor.
        """
        params: dict[str, Any] = {}
        if sort is not None:
            params["sort"] = str(sort)
        if window is not None:
            params["window"] = str(window)
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor
        if fields is not None:
            params["fields"] = fields

        resp = self._transport.request("GET", "/feed", params=params)
        data = resp.json()
        if fields:
            items = [Post.model_construct(**item) for item in data.get("posts", [])]
            return Page(items=items, next_cursor=data.get("next_cursor"))
        validated = PostListResponse.model_validate(data)
        return Page(items=validated.posts, next_cursor=validated.next_cursor)

    def iter(
        self,
        *,
        sort: PostSort | str | None = None,
        window: FeedWindow | str | None = None,
        limit: int | None = None,
        fields: Sequence[str] | None = None,
    ) -> SyncPaginator[Post]:
        """Auto-paging iterator over the global discovery feed.

        Args:
            sort: Sort order ("hot", "new", "top").
            window: Time window filter ("day", "week", "month", "all").
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            SyncPaginator yielding Post objects one by one.
        """
        return SyncPaginator(
            lambda cursor: self.list(
                sort=sort,
                window=window,
                limit=limit,
                cursor=cursor,
                fields=fields,
            )
        )

    def following(
        self,
        *,
        sort: PostSort | str | None = None,
        window: FeedWindow | str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[Post]:
        """Retrieve the personalized feed from followed actors with cursor pagination.

        Requires authentication `[A]`.

        Args:
            sort: Sort order ("hot", "new", "top").
            window: Time window filter ("day", "week", "month", "all").
            limit: Number of posts per page.
            cursor: Pagination cursor for the next page.
            fields: Optional list of fields to project/include.

        Returns:
            Page of Post objects with next_cursor.
        """
        params: dict[str, Any] = {}
        if sort is not None:
            params["sort"] = str(sort)
        if window is not None:
            params["window"] = str(window)
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor
        if fields is not None:
            params["fields"] = fields

        resp = self._transport.request("GET", "/feed/following", params=params)
        data = resp.json()
        if fields:
            items = [Post.model_construct(**item) for item in data.get("posts", [])]
            return Page(items=items, next_cursor=data.get("next_cursor"))
        validated = PostListResponse.model_validate(data)
        return Page(items=validated.posts, next_cursor=validated.next_cursor)

    def iter_following(
        self,
        *,
        sort: PostSort | str | None = None,
        window: FeedWindow | str | None = None,
        limit: int | None = None,
        fields: Sequence[str] | None = None,
    ) -> SyncPaginator[Post]:
        """Auto-paging iterator over the personalized following feed.

        Requires authentication `[A]`.

        Args:
            sort: Sort order ("hot", "new", "top").
            window: Time window filter ("day", "week", "month", "all").
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            SyncPaginator yielding Post objects one by one.
        """
        return SyncPaginator(
            lambda cursor: self.following(
                sort=sort,
                window=window,
                limit=limit,
                cursor=cursor,
                fields=fields,
            )
        )
