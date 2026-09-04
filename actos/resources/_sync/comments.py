# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Comments resource for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._pagination import Page, SyncPaginator
from actos.resources._sync.base import BaseResource
from actos.types import (
    Comment,
    CommentDetail,
    CommentNode,
    CommentThreadResponse,
)

if TYPE_CHECKING:
    from collections.abc import Sequence


class CommentsResource(BaseResource):
    """Handles comment creation, threaded traversal, updates, and deletion."""

    def create(
        self,
        post_id: str,
        body: str,
        *,
        parent_id: str | None = None,
        attachments: Sequence[str] | None = None,
    ) -> Comment:
        """Post a new comment or reply to an existing comment.

        Requires authentication `[A]`.

        Supports nested comments via `parent_id`. The depth limit (32) is enforced
        by the server; the SDK forwards any server validation errors (§389).

        Args:
            post_id: ID of the post being commented on (`c_...`).
            body: Comment text / markdown content.
            parent_id: Optional ID of the parent comment being replied to (`c_...`).
            attachments: Optional list of attachment upload IDs.

        Returns:
            The created Comment object.
        """
        payload: dict[str, Any] = {"body": body}
        if parent_id is not None:
            payload["parent_id"] = parent_id
        if attachments is not None:
            payload["attachment_ids"] = list(attachments)

        resp = self._transport.request(
            "POST",
            f"/posts/{quote(post_id, safe='')}/comments",
            json=payload,
        )
        return Comment.model_validate(resp.json())

    def list(
        self,
        post_id: str,
        *,
        sort: str | None = None,
        depth: int | None = None,
        parent: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        body_html: bool | None = None,
    ) -> Page[CommentNode]:
        """List the hierarchical comment tree/forest for a post with cursor pagination.

        Strictly does not support `fields` parameter.

        Args:
            post_id: ID of the post (`c_...`).
            sort: Sort ordering (`"top"` | `"new"`).
            depth: Maximum depth of nested replies to fetch.
            parent: Filter tree to a specific parent comment ID.
            limit: Number of top-level comments to return.
            cursor: Pagination cursor for the next page of top-level comments.
            body_html: If true, request server-rendered HTML for comment bodies.

        Returns:
            Page of CommentNode objects, each containing its nested replies.
        """
        params: dict[str, Any] = {}
        if sort is not None:
            params["sort"] = sort
        if depth is not None:
            params["depth"] = depth
        if parent is not None:
            params["parent"] = parent
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor
        if body_html is not None:
            params["body_html"] = body_html

        resp = self._transport.request(
            "GET",
            f"/posts/{quote(post_id, safe='')}/comments",
            params=params,
        )
        data = CommentThreadResponse.model_validate(resp.json())
        return Page(items=data.comments, next_cursor=data.next_cursor)

    def iter(
        self,
        post_id: str,
        *,
        sort: str | None = None,
        depth: int | None = None,
        parent: str | None = None,
        limit: int | None = None,
        body_html: bool | None = None,
    ) -> SyncPaginator[CommentNode]:
        """Auto-paging iterator over top-level comment nodes in a post's comment thread.

        Args:
            post_id: ID of the post (`c_...`).
            sort: Sort ordering.
            depth: Maximum depth of nested replies to fetch.
            parent: Filter tree to a specific parent comment ID.
            limit: Optional maximum number of items per page.
            body_html: If true, request server-rendered HTML for comment bodies.

        Returns:
            SyncPaginator yielding CommentNode objects one by one.
        """
        return SyncPaginator(
            lambda cursor: self.list(
                post_id,
                sort=sort,
                depth=depth,
                parent=parent,
                limit=limit,
                cursor=cursor,
                body_html=body_html,
            )
        )

    def get(self, id: str) -> CommentDetail:
        """Retrieve a single comment along with its ancestor chain back to the root.

        Soft-deletion Note:
            Unlike posts which raise `GoneError` (HTTP 410) when deleted, a soft-deleted comment
            returns HTTP 200 OK with `comment.deleted: True` and `comment.body: "[silindi]"`
            to preserve the reply tree for descendants.

        Args:
            id: Unique identifier of the comment (`c_...`).

        Returns:
            CommentDetail containing the comment and its ancestor list.

        Raises:
            NotFoundError: If the comment never existed (HTTP 404).
        """
        resp = self._transport.request("GET", f"/comments/{quote(id, safe='')}")
        return CommentDetail.model_validate(resp.json())

    def update(self, id: str, body: str) -> Comment:
        """Update the body text of an existing comment.

        Requires authentication `[A]`.

        Args:
            id: Unique identifier of the comment.
            body: Updated comment body text.

        Returns:
            The updated Comment object.
        """
        payload = {"body": body}
        resp = self._transport.request(
            "PATCH",
            f"/comments/{quote(id, safe='')}",
            json=payload,
        )
        return Comment.model_validate(resp.json())

    def delete(self, id: str) -> None:
        """Soft-delete a comment by its ID.

        Requires authentication `[A]`.
        The comment node remains in the tree with masked content so its replies remain accessible.

        Args:
            id: Unique identifier of the comment to delete.
        """
        self._transport.request("DELETE", f"/comments/{quote(id, safe='')}")
