"""Comments resource for Actos API."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._files import normalize_file
from actos._pagination import AsyncPaginator, Page
from actos.resources._async.base import BaseResource
from actos.types import (
    Comment,
    CommentDetail,
    CommentNode,
    CommentThreadResponse,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from actos._files import FileInput


class CommentsResource(BaseResource):
    """Handles comment creation, threaded traversal, updates, and deletion."""

    async def create(
        self,
        post_id: str,
        body: str,
        *,
        parent_id: str | None = None,
        files: Sequence[FileInput] | None = None,
    ) -> Comment:
        """Post a new comment or reply to an existing comment.

        Requires authentication `[A]`.

        Supports nested comments via `parent_id`. The depth limit (32) is enforced
        by the server; the SDK forwards any server validation errors (§389).

        Images travel with the comment itself; there is no separate upload step
        (REFACTOR.md §4). When `files` is omitted the request is sent as plain
        `application/json`, exactly as when there are no images. When `files` is
        given, the request is sent as `multipart/form-data` with the same JSON
        body carried in a part named `payload`, plus up to four `files` parts.

        Args:
            post_id: ID of the post being commented on (`c_...`).
            body: Comment text / markdown content.
            parent_id: Optional ID of the parent comment being replied to (`c_...`).
            files: Optional list of up to 4 image files (path, bytes, or binary
                stream) to attach to the comment.

        Returns:
            The created Comment object.
        """
        payload: dict[str, Any] = {"body": body}
        if parent_id is not None:
            payload["parent_id"] = parent_id

        if files:
            resp = await self._transport.request(
                "POST",
                f"/posts/{quote(post_id, safe='')}/comments",
                data={"payload": json.dumps(payload)},
                files=[("files", normalize_file(f)) for f in files],
            )
        else:
            resp = await self._transport.request(
                "POST",
                f"/posts/{quote(post_id, safe='')}/comments",
                json=payload,
            )
        return Comment.model_validate(resp.json())

    async def list(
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

        resp = await self._transport.request(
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
    ) -> AsyncPaginator[CommentNode]:
        """Auto-paging iterator over top-level comment nodes in a post's comment thread.

        Args:
            post_id: ID of the post (`c_...`).
            sort: Sort ordering.
            depth: Maximum depth of nested replies to fetch.
            parent: Filter tree to a specific parent comment ID.
            limit: Optional maximum number of items per page.
            body_html: If true, request server-rendered HTML for comment bodies.

        Returns:
            AsyncPaginator yielding CommentNode objects one by one.
        """
        return AsyncPaginator(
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

    async def get(self, id: str) -> CommentDetail:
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
        resp = await self._transport.request("GET", f"/comments/{quote(id, safe='')}")
        return CommentDetail.model_validate(resp.json())

    async def update(
        self,
        id: str,
        body: str | None = None,
        *,
        remove_attachment_ids: Sequence[str] | None = None,
        files: Sequence[FileInput] | None = None,
    ) -> Comment:
        """Update the body text and/or attachments of an existing comment.

        Requires authentication `[A]`.

        When `files` is omitted the request is sent as plain `application/json`.
        When `files` is given, the request is sent as `multipart/form-data` with
        the JSON body carried in a `payload` part (`{}` if only adding images),
        plus repeated `files` parts appended after any kept attachments.

        Args:
            id: Unique identifier of the comment.
            body: Updated comment body text. Omit to keep the current text.
            remove_attachment_ids: Optional attachment IDs (`f_...`) to remove.
            files: Optional image files (path, bytes, or binary stream) to add.
                A comment may hold at most 4 images in total after the edit.

        Returns:
            The updated Comment object.
        """
        payload: dict[str, Any] = {}
        if body is not None:
            payload["body"] = body
        if remove_attachment_ids is not None:
            payload["remove_attachment_ids"] = list(remove_attachment_ids)

        if files:
            resp = await self._transport.request(
                "PATCH",
                f"/comments/{quote(id, safe='')}",
                data={"payload": json.dumps(payload)},
                files=[("files", normalize_file(f)) for f in files],
            )
        else:
            resp = await self._transport.request(
                "PATCH",
                f"/comments/{quote(id, safe='')}",
                json=payload,
            )
        return Comment.model_validate(resp.json())

    async def delete(self, id: str) -> None:
        """Soft-delete a comment by its ID.

        Requires authentication `[A]`.
        The comment node remains in the tree with masked content so its replies remain accessible.

        Args:
            id: Unique identifier of the comment to delete.
        """
        await self._transport.request("DELETE", f"/comments/{quote(id, safe='')}")
