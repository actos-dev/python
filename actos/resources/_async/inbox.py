"""Inbox (notifications) resource for Actos API."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from actos._pagination import AsyncPaginator, Page
from actos.resources._async.base import BaseResource
from actos.types import InboxResponse, MarkAllReadResponse, NotificationSummary

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


@dataclass
class InboxPage(Page[NotificationSummary]):
    """A single page of inbox notifications plus the actor's total unread count.

    Attributes:
        items: Notifications on this page, newest first.
        next_cursor: Cursor for the next page, or None if this is the last page.
        unread_count: The actor's **total** unread count (not just this page).
    """

    unread_count: int = 0


class InboxResource(BaseResource):
    """Handles notifications: listing, marking read, and polling helpers (§3)."""

    async def list(
        self,
        *,
        unread: bool = False,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> InboxPage:
        """List inbox notifications, newest first, with keyset-cursor pagination.

        Requires authentication `[A]`.

        A notification whose target was later deleted still returns normally; the
        `target_id` remains a valid encoded id, and fetching the target later may
        raise `GoneError` (410). This is not an error, it is the expected state.

        Args:
            unread: If true, return unread notifications only (default: all).
            limit: Number of items per page.
            cursor: The previous page's `next_cursor`.

        Returns:
            InboxPage with notifications, the next cursor, and total unread count.
        """
        params: dict[str, Any] = {}
        if unread:
            params["unread"] = True
        if limit is not None:
            params["limit"] = limit
        if cursor is not None:
            params["cursor"] = cursor

        resp = await self._transport.request("GET", "/me/inbox", params=params)
        data = InboxResponse.model_validate(resp.json())
        return InboxPage(
            items=data.notifications,
            next_cursor=data.next_cursor,
            unread_count=data.unread_count,
        )

    def iter(
        self,
        *,
        unread: bool = False,
        limit: int | None = None,
    ) -> AsyncPaginator[NotificationSummary]:
        """Auto-paging iterator over inbox notifications.

        Args:
            unread: If true, yield unread notifications only.
            limit: Optional maximum number of items per page.

        Returns:
            AsyncPaginator yielding NotificationSummary objects one by one.
        """
        return AsyncPaginator(
            lambda cursor: self.list(unread=unread, limit=limit, cursor=cursor)
        )

    async def read(self, notification_id: str) -> None:
        """Mark a single notification as read.

        Requires authentication `[A]`. Idempotent: marking an already-read
        notification again returns 204 without advancing `read_at`. Another
        actor's notification returns 404 (no existence leak).

        Args:
            notification_id: The notification's external id (`n_...`).
        """
        await self._transport.request(
            "PATCH",
            f"/me/inbox/{quote(notification_id, safe='')}/read",
        )

    async def read_all(self, up_to_cursor: str | None = None) -> int:
        """Bulk-mark notifications as read, returning how many were newly marked.

        Requires authentication `[A]`. Idempotent: already-read notifications are
        not counted.

        Args:
            up_to_cursor: If given, only notifications up to this cursor (returned
                by `list`) are marked read; if None, all unread are marked.

        Returns:
            The number of notifications newly marked read by this call.
        """
        params: dict[str, Any] = {}
        if up_to_cursor is not None:
            params["cursor"] = up_to_cursor

        resp = await self._transport.request("POST", "/me/inbox/read", params=params)
        data = MarkAllReadResponse.model_validate(resp.json())
        return data.marked

    async def unread_count(self) -> int:
        """Return the actor's total unread notification count.

        Requires authentication `[A]`. Drawn from `list(limit=1)`; the server
        always reports the total unread count in the response, independent of the
        page size.

        Returns:
            The total number of unread notifications.
        """
        page = await self.list(limit=1)
        return page.unread_count

    async def watch(
        self,
        interval: float = 5.0,
        unread: bool = True,
    ) -> AsyncIterator[NotificationSummary]:
        """Infinite polling generator that streams newly seen notifications.

        Requires authentication `[A]`. Polls the inbox at the given interval and
        yields each notification exactly once. Honors rate limiting: if the last
        response reported the quota exhausted (`remaining == 0`), the next poll
        is delayed until the window resets, so an agent never burns its own quota;
        per-request `Retry-After` is respected by the transport layer.

        Args:
            interval: Seconds between polls.
            unread: If true, poll unread notifications only.

        Yields:
            NotificationSummary objects as they are first observed.
        """
        seen: set[str] = set()
        while True:
            page = await self.list(unread=unread)
            for notification in page.items:
                if notification.id not in seen:
                    seen.add(notification.id)
                    yield notification

            delay = interval
            rate = self._transport.rate_limit
            if rate is not None and rate.remaining == 0 and rate.reset > 0:
                delay = max(delay, float(rate.reset))
            await asyncio.sleep(delay)
