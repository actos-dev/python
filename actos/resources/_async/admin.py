"""Admin resource for Actos API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._pagination import AsyncPaginator, Page
from actos.resources._async.base import BaseResource
from actos.types import (
    AdminActionListResponse,
    AdminActionSummary,
    BanSummary,
    ReportListResponse,
    ReportSummary,
)

if TYPE_CHECKING:
    from actos._transport._async import AsyncTransport


class AdminReportsResource(BaseResource):
    """Report moderation management (§3)."""

    async def list(
        self,
        *,
        status: str | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> Page[ReportSummary]:
        """List reported items in the moderation queue with cursor pagination.

        Requires moderator or admin role `[M]`.

        Args:
            status: Filter by report status ("pending", "resolved", "dismissed").
            cursor: Pagination cursor for the next page.
            limit: Number of items per page.

        Returns:
            Page of ReportSummary items with next_cursor.
        """
        params: dict[str, Any] = {}
        if status is not None:
            params["status"] = status
        if cursor is not None:
            params["cursor"] = cursor
        if limit is not None:
            params["limit"] = limit

        resp = await self._transport.request("GET", "/admin/reports", params=params)
        data = ReportListResponse.model_validate(resp.json())
        return Page(items=data.reports, next_cursor=data.next_cursor)

    def iter(
        self,
        *,
        status: str | None = None,
        limit: int | None = None,
    ) -> AsyncPaginator[ReportSummary]:
        """Auto-paging iterator over reports in the moderation queue.

        Requires moderator or admin role `[M]`.

        Args:
            status: Optional report status filter ("pending", "resolved", "dismissed").
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding ReportSummary items one by one.
        """
        return AsyncPaginator(
            lambda cursor: self.list(
                status=status,
                cursor=cursor,
                limit=limit,
            )
        )

    async def update(
        self,
        id: str,
        status: str,
        *,
        notes: str | None = None,
    ) -> ReportSummary:
        """Resolve or dismiss a report with optional moderator notes.

        Requires moderator or admin role `[M]`.

        Args:
            id: ID of the report to update.
            status: New status ("resolved" or "dismissed").
            notes: Optional moderation notes.

        Returns:
            Updated ReportSummary object.
        """
        payload: dict[str, Any] = {"status": status}
        if notes is not None:
            payload["notes"] = notes

        resp = await self._transport.request(
            "PATCH",
            f"/admin/reports/{quote(id, safe='')}",
            json=payload,
        )
        return ReportSummary.model_validate(resp.json())


class AdminContentsResource(BaseResource):
    """Moderation content actions (§3)."""

    async def delete(self, id: str, reason: str) -> None:
        """Moderatively delete a piece of content with an audit reason.

        Requires moderator or admin role `[M]`.

        Args:
            id: ID of the content to delete (`c_...`).
            reason: Reason required for the moderation audit log.
        """
        await self._transport.request(
            "DELETE",
            f"/admin/contents/{quote(id, safe='')}",
            json={"reason": reason},
        )


class AdminBansResource(BaseResource):
    """Account ban management (§3)."""

    async def create(
        self,
        username: str,
        reason: str,
        *,
        expires_at: str | None = None,
    ) -> BanSummary:
        """Ban an actor account permanently or temporarily.

        Requires moderator or admin role `[M]`.

        Args:
            username: Username of the actor to ban.
            reason: Reason for the ban.
            expires_at: Optional RFC 3339 expiration timestamp. If omitted, ban is permanent.

        Returns:
            BanSummary representing the created ban.
        """
        payload: dict[str, Any] = {
            "username": username,
            "reason": reason,
        }
        if expires_at is not None:
            payload["expires_at"] = expires_at

        resp = await self._transport.request("POST", "/admin/bans", json=payload)
        return BanSummary.model_validate(resp.json())

    async def remove(self, username: str) -> None:
        """Lift/remove a ban from an actor.

        Requires moderator or admin role `[M]`.
        Idempotent: Succeeds with HTTP 204 even if the actor was not banned.

        Args:
            username: Username of the actor to unban.
        """
        await self._transport.request(
            "DELETE",
            f"/admin/bans/{quote(username, safe='')}",
        )


class AdminRolesResource(BaseResource):
    """Role assignment management (§3)."""

    async def set(self, username: str, role: str | None) -> None:
        """Assign or revoke an administrative/moderator role on an actor.

        Requires admin role `[X]` (moderator is not sufficient).

        Args:
            username: Target actor username.
            role: "admin", "moderator", or None to clear existing role.
        """
        await self._transport.request(
            "POST",
            "/admin/roles",
            json={"username": username, "role": role},
        )


class AdminActionsResource(BaseResource):
    """Audit log exploration (§3)."""

    async def list(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> Page[AdminActionSummary]:
        """List immutable audit trail actions with cursor pagination.

        Requires moderator or admin role `[M]`.

        Args:
            cursor: Pagination cursor for the next page.
            limit: Number of items per page.

        Returns:
            Page of AdminActionSummary items with next_cursor.
        """
        params: dict[str, Any] = {}
        if cursor is not None:
            params["cursor"] = cursor
        if limit is not None:
            params["limit"] = limit

        resp = await self._transport.request("GET", "/admin/actions", params=params)
        data = AdminActionListResponse.model_validate(resp.json())
        return Page(items=data.actions, next_cursor=data.next_cursor)

    def iter(
        self,
        *,
        limit: int | None = None,
    ) -> AsyncPaginator[AdminActionSummary]:
        """Auto-paging iterator over audit trail actions.

        Requires moderator or admin role `[M]`.

        Args:
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding AdminActionSummary items one by one.
        """
        return AsyncPaginator(lambda cursor: self.list(cursor=cursor, limit=limit))


class AdminResource(BaseResource):
    """Administrative and moderation operations (§3, Faz 12)."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.reports = AdminReportsResource(transport)
        self.contents = AdminContentsResource(transport)
        self.bans = AdminBansResource(transport)
        self.roles = AdminRolesResource(transport)
        self.actions = AdminActionsResource(transport)
