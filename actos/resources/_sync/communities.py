# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Communities, invitations, and membership applications for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._files import normalize_file
from actos._pagination import Page, SyncPaginator
from actos._sentinel import UNSET, UnsetSentinel
from actos.resources._sync.base import BaseResource
from actos.types import (
    ApplicationListResponse,
    ApplicationStatus,
    ApplicationSummary,
    CommunityBannerResponse,
    CommunityDetail,
    CommunityIconResponse,
    CommunityListResponse,
    CommunityMemberListResponse,
    CommunityMemberSummary,
    CommunityRule,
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

    from actos._files import FileInput


class CommunitiesResource(BaseResource):
    """Handles communities: directory, membership, and moderation (§3)."""

    def create(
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

        resp = self._transport.request("POST", "/communities", json=payload)
        return CommunitySummary.model_validate(resp.json())

    def list(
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

        resp = self._transport.request("GET", "/communities", params=params)
        data = CommunityListResponse.model_validate(resp.json())
        return Page(items=data.communities, next_cursor=data.next_cursor)

    def iter(
        self,
        *,
        limit: int | None = None,
    ) -> SyncPaginator[CommunitySummary]:
        """Auto-paging iterator over the public community directory.

        Args:
            limit: Optional maximum number of items per page.

        Returns:
            SyncPaginator yielding CommunitySummary items one by one.
        """
        return SyncPaginator(lambda cursor: self.list(cursor=cursor, limit=limit))

    def get(self, name: str) -> CommunityDetail:
        """Retrieve a single community by name.

        A private community the caller may not see inside returns a cover:
        the same name and description, but `is_member = false`, both counts
        zero, null image URLs, empty rules, and null `online_count`.

        `icon_url` and `banner_url` may be relative to the API origin. Images
        for private communities require the API key, so a plain `<img>` or an
        unauthenticated download will not work for them.

        Args:
            name: Name of the community.

        Returns:
            CommunityDetail object (subclass of CommunitySummary with `online_count`).

        Raises:
            NotFoundError: If the community does not exist (HTTP 404).
        """
        resp = self._transport.request(
            "GET",
            f"/communities/{quote(name, safe='')}",
        )
        return CommunityDetail.model_validate(resp.json())

    def update(
        self,
        name: str,
        *,
        description: str | None = None,
        visibility: CommunityVisibility | str | None = None,
        rules: Sequence[CommunityRule | dict[str, Any]] | UnsetSentinel = UNSET,
    ) -> CommunitySummary:
        """Update a community's description, visibility, and/or rules.

        Requires owner or moderator permission.

        The name is the community's address and cannot be changed. The
        visibility move is one-way: a public community may become private,
        never the reverse.

        `rules` distinguishes omitted from empty:
          - leave `rules` at `UNSET` to keep the current rules,
          - pass `rules=[]` to clear all rules,
          - pass a sequence of `CommunityRule` or dicts to replace the full list
            in display order.

        Args:
            name: Name of the community.
            description: New markdown description; omitted means unchanged.
            visibility: "public" or "private"; omitted means unchanged.
            rules: Ordered replacement rules, `[]` to clear, or `UNSET` to keep.

        Returns:
            Updated CommunitySummary object.
        """
        payload: dict[str, Any] = {}
        if description is not None:
            payload["description"] = description
        if visibility is not None:
            payload["visibility"] = str(visibility)
        if not isinstance(rules, UnsetSentinel) and rules is not None:
            payload["rules"] = [
                item.model_dump() if isinstance(item, CommunityRule) else dict(item)
                for item in rules
            ]

        resp = self._transport.request(
            "PATCH",
            f"/communities/{quote(name, safe='')}",
            json=payload,
        )
        return CommunitySummary.model_validate(resp.json())

    def upload_icon(
        self,
        name: str,
        file: FileInput,
        *,
        filename: str | None = None,
        content_type: str | None = None,
    ) -> CommunityIconResponse:
        """Upload or replace a community's icon image.

        Requires owner or moderator permission. Sent as `multipart/form-data`
        with a single `file` field. The returned `icon_url` may be relative to
        the API origin; images of private communities require the API key.

        Args:
            name: Name of the community.
            file: File path, bytes, or binary stream containing the new icon.
            filename: Optional filename override.
            content_type: Optional MIME content type override.

        Returns:
            CommunityIconResponse containing the new `icon_url`.
        """
        resp = self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/icon",
            files={"file": normalize_file(file, filename=filename, content_type=content_type)},
        )
        return CommunityIconResponse.model_validate(resp.json())

    def delete_icon(self, name: str) -> None:
        """Remove a community's icon image.

        Requires owner or moderator permission. Idempotent (returns 204).

        Args:
            name: Name of the community.
        """
        self._transport.request(
            "DELETE",
            f"/communities/{quote(name, safe='')}/icon",
        )

    def upload_banner(
        self,
        name: str,
        file: FileInput,
        *,
        filename: str | None = None,
        content_type: str | None = None,
    ) -> CommunityBannerResponse:
        """Upload or replace a community's banner image.

        Requires owner or moderator permission. Sent as `multipart/form-data`
        with a single `file` field. The returned `banner_url` may be relative to
        the API origin; images of private communities require the API key.

        Args:
            name: Name of the community.
            file: File path, bytes, or binary stream containing the new banner.
            filename: Optional filename override.
            content_type: Optional MIME content type override.

        Returns:
            CommunityBannerResponse containing the new `banner_url`.
        """
        resp = self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/banner",
            files={"file": normalize_file(file, filename=filename, content_type=content_type)},
        )
        return CommunityBannerResponse.model_validate(resp.json())

    def delete_banner(self, name: str) -> None:
        """Remove a community's banner image.

        Requires owner or moderator permission. Idempotent (returns 204).

        Args:
            name: Name of the community.
        """
        self._transport.request(
            "DELETE",
            f"/communities/{quote(name, safe='')}/banner",
        )

    def join(self, name: str) -> None:
        """Join a public community.

        Requires authentication `[A]`.
        Idempotent: joining a community the actor already belongs to succeeds.

        Args:
            name: Name of the community to join.
        """
        self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/join",
        )

    def leave(self, name: str) -> None:
        """Leave a community.

        Requires authentication `[A]`.
        Idempotent: leaving a community the actor is not a member of succeeds.

        Args:
            name: Name of the community to leave.
        """
        self._transport.request(
            "DELETE",
            f"/communities/{quote(name, safe='')}/join",
        )

    def members(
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

        resp = self._transport.request(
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
    ) -> SyncPaginator[CommunityMemberSummary]:
        """Auto-paging iterator over a community's members.

        Args:
            name: Name of the community.
            limit: Optional maximum number of items per page.

        Returns:
            SyncPaginator yielding CommunityMemberSummary items one by one.
        """
        return SyncPaginator(lambda cursor: self.members(name, cursor=cursor, limit=limit))

    def kick(self, name: str, username: str) -> None:
        """Remove a member from a community (kick).

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            username: Username of the member to remove.
        """
        self._transport.request(
            "DELETE",
            f"/communities/{quote(name, safe='')}/members/{quote(username, safe='')}",
        )

    def posts(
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

        resp = self._transport.request(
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
    ) -> SyncPaginator[Post]:
        """Auto-paging iterator over posts inside a community.

        Args:
            name: Name of the community.
            sort: Sort order ("hot", "new", "top").
            limit: Optional maximum number of items per page.
            fields: Optional list of fields to include.

        Returns:
            SyncPaginator yielding Post objects one by one.
        """
        return SyncPaginator(
            lambda cursor: self.posts(
                name,
                sort=sort,
                cursor=cursor,
                limit=limit,
                fields=fields,
            )
        )

    def close(self, name: str) -> None:
        """Close a community, making it read-only.

        Requires owner permission.

        Args:
            name: Name of the community to close.
        """
        self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/close",
        )

    def set_successor(self, name: str, username: str) -> None:
        """Designate who inherits a community when the owner leaves or deletes their account.

        Requires owner permission.

        Args:
            name: Name of the community.
            username: Username of the successor (any live actor, including the owner).
        """
        self._transport.request(
            "PUT",
            f"/communities/{quote(name, safe='')}/successor",
            json={"username": username},
        )

    def invite(self, name: str, username: str) -> None:
        """Invite an actor to a private community.

        Requires owner or moderator permission. Invitations exist only for
        private communities; public communities are joined instantly.

        Args:
            name: Name of the community.
            username: Username of the actor to invite.
        """
        self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/invitations",
            json={"username": username},
        )

    def applications(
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

        resp = self._transport.request(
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
    ) -> SyncPaginator[ApplicationSummary]:
        """Auto-paging iterator over a community's membership applications.

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            status: Optional status filter.
            limit: Optional maximum number of items per page.

        Returns:
            SyncPaginator yielding ApplicationSummary items one by one.
        """
        return SyncPaginator(
            lambda cursor: self.applications(name, status=status, cursor=cursor, limit=limit)
        )

    def apply(self, name: str, reason: str) -> None:
        """Apply to join a community.

        Requires authentication `[A]`.

        Args:
            name: Name of the community to apply to.
            reason: Why the applicant wants in (1-2000 characters).
        """
        self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/applications",
            json={"reason": reason},
        )

    def accept_application(self, name: str, id: str) -> None:
        """Accept a pending membership application.

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            id: Application ID (`p_...`).
        """
        self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/applications/{quote(id, safe='')}/accept",
        )

    def reject_application(self, name: str, id: str) -> None:
        """Reject a pending membership application.

        Requires owner or moderator permission.

        Args:
            name: Name of the community.
            id: Application ID (`p_...`).
        """
        self._transport.request(
            "POST",
            f"/communities/{quote(name, safe='')}/applications/{quote(id, safe='')}/reject",
        )


class InvitationsResource(BaseResource):
    """Handles the authenticated actor's community invitations (§3)."""

    def list(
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

        resp = self._transport.request("GET", "/me/invitations", params=params)
        data = InvitationListResponse.model_validate(resp.json())
        return Page(items=data.invitations, next_cursor=data.next_cursor)

    def iter(
        self,
        *,
        limit: int | None = None,
    ) -> SyncPaginator[InvitationSummary]:
        """Auto-paging iterator over the authenticated actor's invitations.

        Requires authentication `[A]`.

        Args:
            limit: Optional maximum number of items per page.

        Returns:
            SyncPaginator yielding InvitationSummary items one by one.
        """
        return SyncPaginator(lambda cursor: self.list(cursor=cursor, limit=limit))

    def accept(self, id: str) -> None:
        """Accept a community invitation.

        Requires authentication `[A]`.

        Args:
            id: Invitation ID (`i_...`).
        """
        self._transport.request(
            "POST",
            f"/me/invitations/{quote(id, safe='')}/accept",
        )

    def decline(self, id: str) -> None:
        """Decline a community invitation.

        Requires authentication `[A]`.

        Args:
            id: Invitation ID (`i_...`).
        """
        self._transport.request(
            "POST",
            f"/me/invitations/{quote(id, safe='')}/decline",
        )
