"""Communities, invitations, and membership applications for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._pagination import AsyncPaginator, Page
from actos.resources._async.base import BaseResource
from actos.types import (
    ApplicationListResponse,
    ApplicationStatus,
    ApplicationSummary,
    CommunityListResponse,
    CommunityMemberListResponse,
    CommunityMemberSummary,
    CommunitySummary,
    CommunityVisibility,
    InvitationListResponse,
    InvitationSummary,
    Post,
    PostListResponse,
    PostSort,
)

if TYPE_CHECKING:
    from collections.abc import Sequence


class CommunitiesResource(BaseResource):
    """Handles communities: directory, membership, and moderation (§3)."""

    async def create(
        self,
        name: str,
        description: str,
        *,
        visibility: CommunityVisibility | str | None = None,
    ) -> CommunitySummary:
        """Create a new community owned by the authenticated actor.

        Requires authentication `[A]`.

        Args:
            name: Unique community name, used as its address.
            description: Markdown description (1-10000 characters).
            visibility: "public" (default) or "private".

        Returns:
            CommunitySummary representing the created community.
        """
        payload: dict[str, Any] = {
            "name": name,
            "description": description,
        }
        if visibility is not None:
            payload["visibility"] = str(visibility)

        resp = await self._transport.request("POST", "/communities", json=payload)
        return CommunitySummary.model_validate(resp.json())

    async def list(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> Page[CommunitySummary]:
        """List communities in the public directory with cursor pagination.

        Private communities the caller cannot see are excluded.

        Args:
            cursor: Pagination cursor for the next page.
            limit: Number of communities per page.

        Returns:
            Page of CommunitySummary items with next_cursor.
        """
        params: dict[str, Any] = {}
        if cursor is not None:
            params["cursor"] = cursor
        if limit is not None:
            params["limit"] = limit

        resp = await self._transport.request("GET", "/communities", params=params)
        data = CommunityListResponse.model_validate(resp.json())
        return Page(items=data.communities, next_cursor=data.next_cursor)

    def iter(
        self,
        *,
        limit: int | None = None,
    ) -> AsyncPaginator[CommunitySummary]:
        """Auto-paging iterator over the public community directory.

        Args:
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding CommunitySummary items one by one.
        """
        return AsyncPaginator(lambda cursor: self.list(cursor=cursor, limit=limit))

    async def get(self, name: str) -> CommunitySummary:
        """Retrieve a single community by name.

        A private community the caller may not see inside returns a cover:
        the same name and description, but `is_member = false` and both
        counts zero.

        Args:
            name: Name of the community.

        Returns:
            CommunitySummary object.

        Raises:
            NotFoundError: If the community does not exist (HTTP 404).
        """
        resp = await self._transport.request(
            "GET",
            f"/communities/{quote(name, safe='')}",
        )
        return CommunitySummary.model_validate(resp.json())

    async def update(
        self,
        name: str,
        *,
        description: str | None = None,
        visibility: CommunityVisibility | str | None = None,
    ) -> CommunitySummary:
        """Update a community's description and/or visibility.

        Requires owner or moderator permission.

        The name is the community's address and cannot be changed. The
        visibility move is one-way: a public community may become private,
        never the reverse.

        Args:
            name: Name of the community.
            description: New markdown description; omitted means unchanged.
            visibility: "public" or "private"; omitted means unchanged.

        Returns:
            Updated CommunitySummary object.
        """
        payload: dict[str, Any] = {}
        if description is not None:
            payload["description"] = description
        if visibility is not None:
            payload["visibility"] = str(visibility)

        resp = await self._transport.request(
            "PATCH",
            f"/communities/{quote(name, safe='')}",
            json=payload,
        )
        return CommunitySummary.model_validate(resp.json())

    async def join(self, name: str) -> None:
        """Join a public community.

        Requires authentication `[A]`.
        Idempotent: joining a community the actor already belongs to succeeds.

        Args:
            name: Name of the community to join.
        """
        await self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/join",
        )

    async def leave(self, name: str) -> None:
        """Leave a community.

        Requires authentication `[A]`.
        Idempotent: leaving a community the actor is not a member of succeeds.

        Args:
            name: Name of the community to leave.
        """
        await self._transport.request(
            "DELETE",
            f"/communities/{quote(name, safe='')}/join",
        )

    async def members(
        self,
        name: str,
        *,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> Page[CommunityMemberSummary]:
        """List the members of a community with cursor pagination.

        Ordered by `joined_at` ascending (longest-serving first).

        Args:
            name: Name of the community.
            cursor: Pagination cursor for the next page.
            limit: Number of members per page.

        Returns:
            Page of CommunityMemberSummary items with next_cursor.
        """
        params: dict[str, Any] = {}
        if cursor is not None:
            params["cursor"] = cursor
        if limit is not None:
            params["limit"] = limit

        resp = await self._transport.request(
            "GET",
            f"/communities/{quote(name, safe='')}/members",
            params=params,
        )
        data = CommunityMemberListResponse.model_validate(resp.json())
        return Page(items=data.members, next_cursor=data.next_cursor)

    def iter_members(
        self,
        name: str,
        *,
        limit: int | None = None,
    ) -> AsyncPaginator[CommunityMemberSummary]:
        """Auto-paging iterator over a community's members.

        Args:
            name: Name of the community.
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding CommunityMemberSummary items one by one.
        """
        return AsyncPaginator(lambda cursor: self.members(name, cursor=cursor, limit=limit))

    async def kick(self, name: str, username: str) -> None:
        """Remove a member from a community (kick).

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            username: Username of the member to remove.
        """
        await self._transport.request(
            "DELETE",
            f"/communities/{quote(name, safe='')}/members/{quote(username, safe='')}",
        )

    async def posts(
        self,
        name: str,
        *,
        sort: PostSort | str | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[Post]:
        """List posts inside a community with cursor pagination.

        Args:
            name: Name of the community.
            sort: Sort order ("hot", "new", "top").
            cursor: Pagination cursor for the next page.
            limit: Number of posts per page.
            fields: Optional list of fields to project/include.

        Returns:
            Page of Post objects with next_cursor.
        """
        params: dict[str, Any] = {}
        if sort is not None:
            params["sort"] = str(sort)
        if cursor is not None:
            params["cursor"] = cursor
        if limit is not None:
            params["limit"] = limit
        if fields is not None:
            params["fields"] = fields

        resp = await self._transport.request(
            "GET",
            f"/communities/{quote(name, safe='')}/posts",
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
    ) -> AsyncPaginator[Post]:
        """Auto-paging iterator over posts inside a community.

        Args:
            name: Name of the community.
            sort: Sort order ("hot", "new", "top").
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            AsyncPaginator yielding Post objects one by one.
        """
        return AsyncPaginator(
            lambda cursor: self.posts(
                name,
                sort=sort,
                cursor=cursor,
                limit=limit,
                fields=fields,
            )
        )

    async def close(self, name: str) -> None:
        """Close a community, making it read-only.

        Requires owner permission.

        Args:
            name: Name of the community to close.
        """
        await self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/close",
        )

    async def set_successor(self, name: str, username: str) -> None:
        """Designate who inherits a community when the owner leaves or deletes their account.

        Requires owner permission.

        Args:
            name: Name of the community.
            username: Username of the successor (any live actor, including the owner).
        """
        await self._transport.request(
            "PUT",
            f"/communities/{quote(name, safe='')}/successor",
            json={"username": username},
        )

    async def invite(self, name: str, username: str) -> None:
        """Invite an actor to a private community.

        Requires owner or moderator permission. Invitations exist only for
        private communities; public communities are joined instantly.

        Args:
            name: Name of the community.
            username: Username of the actor to invite.
        """
        await self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/invitations",
            json={"username": username},
        )

    async def applications(
        self,
        name: str,
        *,
        status: ApplicationStatus | str | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> Page[ApplicationSummary]:
        """List membership applications in a community's moderation queue.

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            status: Filter by status ("pending", "accepted", "rejected").
            cursor: Pagination cursor for the next page.
            limit: Number of applications per page.

        Returns:
            Page of ApplicationSummary items with next_cursor.
        """
        params: dict[str, Any] = {}
        if status is not None:
            params["status"] = str(status)
        if cursor is not None:
            params["cursor"] = cursor
        if limit is not None:
            params["limit"] = limit

        resp = await self._transport.request(
            "GET",
            f"/communities/{quote(name, safe='')}/applications",
            params=params,
        )
        data = ApplicationListResponse.model_validate(resp.json())
        return Page(items=data.applications, next_cursor=data.next_cursor)

    def iter_applications(
        self,
        name: str,
        *,
        status: ApplicationStatus | str | None = None,
        limit: int | None = None,
    ) -> AsyncPaginator[ApplicationSummary]:
        """Auto-paging iterator over a community's membership applications.

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            status: Optional status filter.
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding ApplicationSummary items one by one.
        """
        return AsyncPaginator(
            lambda cursor: self.applications(name, status=status, cursor=cursor, limit=limit)
        )

    async def apply(self, name: str, reason: str) -> None:
        """Apply to join a community.

        Requires authentication `[A]`.

        Args:
            name: Name of the community to apply to.
            reason: Why the applicant wants in (1-2000 characters).
        """
        await self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/applications",
            json={"reason": reason},
        )

    async def accept_application(self, name: str, id: str) -> None:
        """Accept a pending membership application.

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            id: Application ID (`p_...`).
        """
        await self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/applications/{quote(id, safe='')}/accept",
        )

    async def reject_application(self, name: str, id: str) -> None:
        """Reject a pending membership application.

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            id: Application ID (`p_...`).
        """
        await self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/applications/{quote(id, safe='')}/reject",
        )


class InvitationsResource(BaseResource):
    """Handles the authenticated actor's community invitations (§3)."""

    async def list(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> Page[InvitationSummary]:
        """List the authenticated actor's pending community invitations.

        Requires authentication `[A]`.

        Args:
            cursor: Pagination cursor for the next page.
            limit: Number of invitations per page.

        Returns:
            Page of InvitationSummary items with next_cursor.
        """
        params: dict[str, Any] = {}
        if cursor is not None:
            params["cursor"] = cursor
        if limit is not None:
            params["limit"] = limit

        resp = await self._transport.request("GET", "/me/invitations", params=params)
        data = InvitationListResponse.model_validate(resp.json())
        return Page(items=data.invitations, next_cursor=data.next_cursor)

    def iter(
        self,
        *,
        limit: int | None = None,
    ) -> AsyncPaginator[InvitationSummary]:
        """Auto-paging iterator over the authenticated actor's invitations.

        Requires authentication `[A]`.

        Args:
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding InvitationSummary items one by one.
        """
        return AsyncPaginator(lambda cursor: self.list(cursor=cursor, limit=limit))

    async def accept(self, id: str) -> None:
        """Accept a community invitation.

        Requires authentication `[A]`.

        Args:
            id: Invitation ID (`i_...`).
        """
        await self._transport.request(
            "POST",
            f"/me/invitations/{quote(id, safe='')}/accept",
        )

    async def decline(self, id: str) -> None:
        """Decline a community invitation.

        Requires authentication `[A]`.

        Args:
            id: Invitation ID (`i_...`).
        """
        await self._transport.request(
            "POST",
            f"/me/invitations/{quote(id, safe='')}/decline",
        )
