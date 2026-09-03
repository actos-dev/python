# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Tags resource for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._pagination import Page, SyncPaginator
from actos.resources._sync.base import BaseResource
from actos.types import (
    Post,
    PostListResponse,
    PostSort,
    Tag,
    TagListResponse,
    TagMatch,
    TagSearchResponse,
)

if TYPE_CHECKING:
    import builtins
    from collections.abc import Sequence


class TagsResource(BaseResource):
    """Handles tag listing, prefix search, and tagged posts (§3)."""

    def list(
        self,
        *,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> Page[Tag]:
        """List tags ordered by usage count with cursor pagination.

        Strictly does not support `fields` parameter (§0.2).

        Args:
            limit: Number of tags to return per page.
            cursor: Pagination cursor for the next page.

        Returns:
            Page of Tag objects with next_cursor.
        """
        params: dict[str, Any] = {}
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor

        resp = self._transport.request("GET", "/tags", params=params)
        data = TagListResponse.model_validate(resp.json())
        return Page(items=data.tags, next_cursor=data.next_cursor)

    def iter(
        self,
        *,
        limit: int | None = None,
    ) -> SyncPaginator[Tag]:
        """Auto-paging iterator over tags.

        Args:
            limit: Optional maximum number of items per page.

        Returns:
            SyncPaginator yielding Tag objects one by one.
        """
        return SyncPaginator(lambda cursor: self.list(limit=limit, cursor=cursor))

    def search(self, prefix: str) -> builtins.list[TagMatch]:
        """Search tags matching a given prefix.

        Results are capped by a server ceiling; no cursor pagination.

        Args:
            prefix: Tag prefix to search for (with or without # symbol).

        Returns:
            List of TagMatch objects.
        """
        resp = self._transport.request(
            "GET",
            "/tags/search",
            params={"q": prefix.lstrip("#")},
        )
        data = TagSearchResponse.model_validate(resp.json())
        return data.tags

    def posts(
        self,
        name: str,
        *,
        sort: PostSort | str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[Post]:
        """List posts tagged with a specific tag name with cursor pagination.

        Args:
            name: Tag name (with or without # symbol).
            sort: Sort order ("hot", "new", "top").
            limit: Number of posts per page.
            cursor: Pagination cursor for the next page.
            fields: Optional list of fields to project/include.

        Returns:
            Page of Post objects tagged with the given name.
        """
        params: dict[str, Any] = {}
        if sort is not None:
            params["sort"] = str(sort)
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor
        if fields is not None:
            params["fields"] = fields

        tag_name = name.lstrip("#")
        resp = self._transport.request(
            "GET",
            f"/tags/{quote(tag_name, safe='')}/posts",
            params=params,
        )
        data = resp.json()
        if fields:
            items = [Post.model_construct(**item) for item in data.get("posts", [])]
            return Page(items=items, next_cursor=data.get("next_cursor"))
        validated = PostListResponse.model_validate(data)
        return Page(items=validated.posts, next_cursor=validated.next_cursor)

    def iter_posts(
        self,
        name: str,
        *,
        sort: PostSort | str | None = None,
        limit: int | None = None,
        fields: Sequence[str] | None = None,
    ) -> SyncPaginator[Post]:
        """Auto-paging iterator over posts tagged with a specific tag name.

        Args:
            name: Tag name (with or without # symbol).
            sort: Sort order.
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            SyncPaginator yielding Post objects one by one.
        """
        return SyncPaginator(
            lambda cursor: self.posts(
                name,
                sort=sort,
                limit=limit,
                cursor=cursor,
                fields=fields,
            )
        )
