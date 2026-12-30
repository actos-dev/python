# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Posts resource for Actos API."""

from __future__ import annotations

import json
import uuid
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._files import normalize_file
from actos._sentinel import UNSET, UnsetSentinel
from actos.resources._sync.base import BaseResource
from actos.types import Post

if TYPE_CHECKING:
    from collections.abc import Sequence

    from actos._files import FileInput

_DEFAULT = object()


class PostsResource(BaseResource):
    """Handles post creation, retrieval, updates, and deletion."""

    def create(
        self,
        title: str,
        body: str,
        *,
        tags: Sequence[str] | None = None,
        files: Sequence[FileInput] | None = None,
        community: str | None = None,
        cross_post_source: str | None = None,
        idempotency_key: str | object | None = _DEFAULT,
    ) -> Post:
        """Create a new post.

        Requires authentication `[A]`.

        Automatic Idempotency (§2.9):
            - By default, an `Idempotency-Key` header with a unique UUID v4 is automatically generated.
            - To provide your own key (e.g. for deterministic retries), pass a string in `idempotency_key`.
            - To disable idempotency headers completely, pass `idempotency_key=None`. Note that requests
              without an idempotency key will not be retried on 5xx errors to prevent duplicate posts (§2.6).

        Images travel with the post itself; there is no separate upload step
        (REFACTOR.md §4). When `files` is omitted the request is sent as plain
        `application/json`, exactly as when there are no images. When `files` is
        given, the request is sent as `multipart/form-data` with the same JSON
        body carried in a part named `payload`, plus up to four `files` parts.

        Args:
            title: Post title.
            body: Post text / markdown content.
            tags: Optional list of tag names.
            files: Optional list of up to 4 image files (path, bytes, or binary
                stream) to attach to the post.
            community: Optional community name to post into. The author must be a
                member of that community. Omitted means an independent post.
            cross_post_source: Optional external content id (`c_...`) to cross-post
                instead of writing a title/body. When given, `title` and `body` are
                accepted but ignored; the new post is a reference resolved at read time.
            idempotency_key: Unique idempotency key string, None to disable, or omitted for auto-UUID.

        Returns:
            The created Post object.
        """
        if idempotency_key is _DEFAULT:
            actual_key: str | None = str(uuid.uuid4())
        elif isinstance(idempotency_key, str):
            actual_key = idempotency_key
        else:
            actual_key = None

        payload: dict[str, Any] = {
            "title": title,
            "body": body,
        }
        if tags is not None:
            payload["tags"] = list(tags)
        if community is not None:
            payload["community"] = community
        if cross_post_source is not None:
            payload["cross_post_source"] = cross_post_source

        if files:
            resp = self._transport.request(
                "POST",
                "/posts",
                data={"payload": json.dumps(payload)},
                files=[("files", normalize_file(f)) for f in files],
                idempotency_key=actual_key,
            )
        else:
            resp = self._transport.request(
                "POST",
                "/posts",
                json=payload,
                idempotency_key=actual_key,
            )
        return Post.model_validate(resp.json())

    def get(
        self,
        id: str,
        *,
        fields: Sequence[str] | None = None,
    ) -> Post:
        """Retrieve a single post by its ID.

        Reading a single post counts as an open (`open_count`). Listing posts
        (feed, search, community, tag, or actor lists) does not count as an
        impression — call `report_views()` to record card impressions.

        Args:
            id: Unique identifier of the post (`c_...`).
            fields: Optional list of fields to project/include.

        Returns:
            Post object.

        Raises:
            NotFoundError: If the post never existed (HTTP 404).
            GoneError: If the post was deleted (HTTP 410).
        """
        params: dict[str, Any] = {}
        if fields is not None:
            params["fields"] = fields

        resp = self._transport.request(
            "GET",
            f"/posts/{quote(id, safe='')}",
            params=params,
        )
        data = resp.json()
        if fields:
            return Post.model_construct(**data)
        return Post.model_validate(data)

    def update(
        self,
        id: str,
        *,
        title: str | None = None,
        body: str | None = None,
        tags: Sequence[str] | UnsetSentinel = UNSET,
        remove_attachment_ids: Sequence[str] | None = None,
        files: Sequence[FileInput] | None = None,
    ) -> Post:
        """Update the title, body, tags, and/or attachments of an existing post.

        Requires authentication `[A]`.

        `tags` distinguishes omitted from empty:
          - leave `tags` at `UNSET` to keep existing tags,
          - pass `tags=[]` to explicitly clear all tags,
          - pass a non-empty sequence to replace all tags.

        When `files` is omitted the request is sent as plain `application/json`.
        When `files` is given, the request is sent as `multipart/form-data` with
        the JSON body carried in a `payload` part (`{}` if only adding images),
        plus repeated `files` parts appended after any kept attachments.

        Args:
            id: Unique identifier of the post.
            title: New post title.
            body: New post text / markdown content.
            tags: Replacement tags, `[]` to clear, or `UNSET` to keep current tags.
            remove_attachment_ids: Optional attachment IDs (`f_...`) to remove.
            files: Optional image files (path, bytes, or binary stream) to add.
                A post may hold at most 4 images in total after the edit.

        Returns:
            Updated Post object.
        """
        payload: dict[str, Any] = {}
        if title is not None:
            payload["title"] = title
        if body is not None:
            payload["body"] = body
        if not isinstance(tags, UnsetSentinel) and tags is not None:
            payload["tags"] = list(tags)
        if remove_attachment_ids is not None:
            payload["remove_attachment_ids"] = list(remove_attachment_ids)

        if files:
            resp = self._transport.request(
                "PATCH",
                f"/posts/{quote(id, safe='')}",
                data={"payload": json.dumps(payload)},
                files=[("files", normalize_file(f)) for f in files],
            )
        else:
            resp = self._transport.request(
                "PATCH",
                f"/posts/{quote(id, safe='')}",
                json=payload,
            )
        return Post.model_validate(resp.json())

    def report_views(
        self,
        impressions: Sequence[str] | None = None,
        opens: Sequence[str] | None = None,
    ) -> None:
        """Report post impressions and opens (`POST /views`).

        Reading a single post via `get()` already counts as an open; listing
        posts does not count as an impression. Use this method to report which
        post cards viewers actually saw (at least half visible for one second)
        or opened. Each list accepts at most 100 post IDs (`c_...`).

        The SDK's `User-Agent` header already identifies the client type.

        Args:
            impressions: Post IDs whose card was seen.
            opens: Post IDs that were opened.
        """
        payload: dict[str, Any] = {}
        if impressions is not None:
            payload["impressions"] = list(impressions)
        if opens is not None:
            payload["opens"] = list(opens)

        self._transport.request("POST", "/views", json=payload)

    def delete(self, id: str) -> None:
        """Soft-delete a post by its ID.

        Requires authentication `[A]`.

        Args:
            id: Unique identifier of the post.
        """
        self._transport.request(
            "DELETE",
            f"/posts/{quote(id, safe='')}",
        )
