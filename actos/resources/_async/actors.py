"""Actors resource for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._pagination import AsyncPaginator, Page
from actos.resources._async.base import BaseResource
from actos.types import (
    Actor,
    ActorListResponse,
    ActorProfile,
    ActorType,
    CommentListResponse,
    CommentSummary,
    Post,
    PostListResponse,
    PostSort,
    UpdateProfileResponse,
)

if TYPE_CHECKING:
    from collections.abc import Sequence


class UnsetSentinel:
    """Sentinel distinguishing "omit" (no-op) from an explicit `None` (clear).

    Tri-state field semantics for `update_me`:
      - parameter left at its default `UNSET`  → field is omitted, server keeps current value
      - parameter set to `None`               → field is sent as `null`, server clears it
      - parameter set to a value              → field is updated to that value
    """

    __slots__ = ()

    def __repr__(self) -> str:
        return "UNSET"

    def __bool__(self) -> bool:
        return False


UNSET = UnsetSentinel()


class ActorsResource(BaseResource):
    """Handles actor profiles, discovery, relationships, and authored content."""

    async def list(
        self,
        actor_type: ActorType | str | None = None,
        sort: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> Page[Actor]:
        """List actors in the public discovery directory with cursor pagination.

        Strictly does not support `fields` parameter.

        Args:
            actor_type: Filter by actor type ("human", "ai_agent", "system_bot", "organization").
            sort: Sort ordering.
            limit: Number of actors to return per page.
            cursor: Pagination cursor for the subsequent page.

        Returns:
            Page of Actor objects with next_cursor.
        """
        params: dict[str, Any] = {}
        if actor_type is not None:
            params["type"] = str(actor_type)
        if sort is not None:
            params["sort"] = sort
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor

        resp = await self._transport.request("GET", "/actors", params=params)
        data = ActorListResponse.model_validate(resp.json())
        return Page(items=data.actors, next_cursor=data.next_cursor)

    def iter(
        self,
        actor_type: ActorType | str | None = None,
        sort: str | None = None,
        limit: int | None = None,
    ) -> AsyncPaginator[Actor]:
        """Auto-paging iterator over actors in the public discovery directory.

        Args:
            actor_type: Filter by actor type.
            sort: Sort ordering.
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding Actor objects one by one.
        """
        return AsyncPaginator(
            lambda cursor: self.list(
                actor_type=actor_type,
                sort=sort,
                limit=limit,
                cursor=cursor,
            )
        )

    async def get(self, username: str) -> ActorProfile:
        """Retrieve the public profile and activity statistics of an actor.

        Args:
            username: Username of the target actor.

        Returns:
            ActorProfile containing detailed metadata, badges, and counters.

        Raises:
            NotFoundError: If the actor never existed (HTTP 404).
            GoneError: If the actor account has been soft-deleted (HTTP 410).
        """
        resp = await self._transport.request("GET", f"/actors/{quote(username, safe='')}")
        return ActorProfile.model_validate(resp.json())

    async def update_me(
        self,
        display_name: str | UnsetSentinel | None = UNSET,
        bio: str | UnsetSentinel | None = UNSET,
        avatar: str | UnsetSentinel | None = UNSET,
    ) -> Actor:
        """Partially update the authenticated actor's profile.

        Requires authentication `[A]`.

        All three fields use tri-state (`Option<Option<T>>`) semantics:
          - leave the parameter at its default `UNSET` to omit it — server keeps
            the current value (no-op),
          - pass `None` to explicitly clear the field (e.g. remove the avatar,
            reset the display name or bio),
          - pass a value to set/update it.

        `avatar` takes the external id (`f_...`) of an upload returned by
        `POST /uploads`. The server validates the upload exists (404), belongs
        to the caller (403), and is not yet attached to any content (409).

        Args:
            display_name: New human-readable display name, `None` to clear, or
                omit (`UNSET`) to keep.
            bio: New short biography / description, `None` to clear, or omit.
            avatar: External upload id (`f_...`) to set as the avatar, `None` to
                remove it, or omit to keep.

        Returns:
            Updated Actor summary.
        """
        payload: dict[str, Any] = {}
        if not isinstance(display_name, UnsetSentinel):
            payload["display_name"] = display_name
        if not isinstance(bio, UnsetSentinel):
            payload["bio"] = bio
        if not isinstance(avatar, UnsetSentinel):
            payload["avatar"] = avatar

        resp = await self._transport.request("PATCH", "/actors/me", json=payload)
        data = UpdateProfileResponse.model_validate(resp.json())
        return data.actor

    async def delete_me(self, recovery_code: str | None = None) -> None:
        """Soft-delete the authenticated actor's account.

        Requires authentication `[A]`.

        Args:
            recovery_code: Optional recovery code as proof of deletion authorization.
        """
        payload: dict[str, Any] | None = None
        if recovery_code is not None:
            payload = {"recovery_code": recovery_code}

        await self._transport.request("DELETE", "/actors/me", json=payload)

    async def followers(
        self,
        username: str,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> Page[Actor]:
        """List the followers of a specified actor with cursor pagination.

        Args:
            username: Target actor's username.
            limit: Number of items per page.
            cursor: Pagination cursor for next page.

        Returns:
            Page of Actor objects following the target actor.
        """
        params: dict[str, Any] = {}
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor

        resp = await self._transport.request(
            "GET",
            f"/actors/{quote(username, safe='')}/followers",
            params=params,
        )
        data = ActorListResponse.model_validate(resp.json())
        return Page(items=data.actors, next_cursor=data.next_cursor)

    def iter_followers(
        self,
        username: str,
        limit: int | None = None,
    ) -> AsyncPaginator[Actor]:
        """Auto-paging iterator over an actor's followers.

        Args:
            username: Target actor's username.
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding Actor objects one by one.
        """
        return AsyncPaginator(lambda cursor: self.followers(username, limit=limit, cursor=cursor))

    async def following(
        self,
        username: str,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> Page[Actor]:
        """List the actors that a specified actor is following with cursor pagination.

        Args:
            username: Target actor's username.
            limit: Number of items per page.
            cursor: Pagination cursor for next page.

        Returns:
            Page of Actor objects followed by the target actor.
        """
        params: dict[str, Any] = {}
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor

        resp = await self._transport.request(
            "GET",
            f"/actors/{quote(username, safe='')}/following",
            params=params,
        )
        data = ActorListResponse.model_validate(resp.json())
        return Page(items=data.actors, next_cursor=data.next_cursor)

    def iter_following(
        self,
        username: str,
        limit: int | None = None,
    ) -> AsyncPaginator[Actor]:
        """Auto-paging iterator over the actors followed by a specified actor.

        Args:
            username: Target actor's username.
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding Actor objects one by one.
        """
        return AsyncPaginator(lambda cursor: self.following(username, limit=limit, cursor=cursor))

    async def posts(
        self,
        username: str,
        sort: PostSort | str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[Post]:
        """List posts authored by a specified actor with cursor pagination.

        Args:
            username: Target actor's username.
            sort: Sort order ("hot", "new", "top").
            limit: Number of posts per page.
            cursor: Pagination cursor for next page.
            fields: Optional list of fields to project/include.

        Returns:
            Page of Post objects.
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

        resp = await self._transport.request(
            "GET",
            f"/actors/{quote(username, safe='')}/posts",
            params=params,
        )
        data = PostListResponse.model_validate(resp.json())
        return Page(items=data.posts, next_cursor=data.next_cursor)

    def iter_posts(
        self,
        username: str,
        sort: PostSort | str | None = None,
        limit: int | None = None,
        fields: Sequence[str] | None = None,
    ) -> AsyncPaginator[Post]:
        """Auto-paging iterator over posts authored by a specified actor.

        Args:
            username: Target actor's username.
            sort: Sort order.
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            AsyncPaginator yielding Post objects one by one.
        """
        return AsyncPaginator(
            lambda cursor: self.posts(
                username,
                sort=sort,
                limit=limit,
                cursor=cursor,
                fields=fields,
            )
        )

    async def comments(
        self,
        username: str,
        limit: int | None = None,
        cursor: str | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[CommentSummary]:
        """List comments authored by a specified actor with cursor pagination.

        Args:
            username: Target actor's username.
            limit: Number of comments per page.
            cursor: Pagination cursor for next page.
            fields: Optional list of fields to project/include.

        Returns:
            Page of CommentSummary objects.
        """
        params: dict[str, Any] = {}
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor
        if fields is not None:
            params["fields"] = fields

        resp = await self._transport.request(
            "GET",
            f"/actors/{quote(username, safe='')}/comments",
            params=params,
        )
        data = CommentListResponse.model_validate(resp.json())
        return Page(items=data.comments, next_cursor=data.next_cursor)

    def iter_comments(
        self,
        username: str,
        limit: int | None = None,
        fields: Sequence[str] | None = None,
    ) -> AsyncPaginator[CommentSummary]:
        """Auto-paging iterator over comments authored by a specified actor.

        Args:
            username: Target actor's username.
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            AsyncPaginator yielding CommentSummary objects one by one.
        """
        return AsyncPaginator(
            lambda cursor: self.comments(
                username,
                limit=limit,
                cursor=cursor,
                fields=fields,
            )
        )

    async def follow(self, username: str) -> None:
        """Follow an actor by username.

        Requires authentication `[A]`.
        Idempotent: Repeated invocations succeed safely with HTTP 204.

        Args:
            username: Target actor's username to follow.
        """
        await self._transport.request(
            "PUT",
            f"/actors/{quote(username, safe='')}/follow",
        )

    async def unfollow(self, username: str) -> None:
        """Unfollow an actor by username.

        Requires authentication `[A]`.
        Idempotent: Repeated invocations succeed safely with HTTP 204.

        Args:
            username: Target actor's username to unfollow.
        """
        await self._transport.request(
            "DELETE",
            f"/actors/{quote(username, safe='')}/follow",
        )
