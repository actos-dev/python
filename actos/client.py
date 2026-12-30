"""Top-level Actos SDK clients: Actos (sync) and AsyncActos (async)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from actos._transport._async import AsyncTransport
from actos._transport._sync import SyncTransport
from actos.resources._async import (
    ActorsResource as AsyncActorsResource,
)
from actos.resources._async import (
    AdminResource as AsyncAdminResource,
)
from actos.resources._async import (
    AuthResource as AsyncAuthResource,
)
from actos.resources._async import (
    CommentsResource as AsyncCommentsResource,
)
from actos.resources._async import (
    CommunitiesResource as AsyncCommunitiesResource,
)
from actos.resources._async import (
    FeedResource as AsyncFeedResource,
)
from actos.resources._async import (
    InboxResource as AsyncInboxResource,
)
from actos.resources._async import (
    InvitationsResource as AsyncInvitationsResource,
)
from actos.resources._async import (
    LegalResource as AsyncLegalResource,
)
from actos.resources._async import (
    MetaResource as AsyncMetaResource,
)
from actos.resources._async import (
    PostsResource as AsyncPostsResource,
)
from actos.resources._async import (
    ReportsResource as AsyncReportsResource,
)
from actos.resources._async import (
    SavesResource as AsyncSavesResource,
)
from actos.resources._async import (
    SearchResource as AsyncSearchResource,
)
from actos.resources._async import (
    TagsResource as AsyncTagsResource,
)
from actos.resources._async import (
    VotesResource as AsyncVotesResource,
)
from actos.resources._sync import (
    ActorsResource as SyncActorsResource,
)
from actos.resources._sync import (
    AdminResource as SyncAdminResource,
)
from actos.resources._sync import (
    AuthResource as SyncAuthResource,
)
from actos.resources._sync import (
    CommentsResource as SyncCommentsResource,
)
from actos.resources._sync import (
    CommunitiesResource as SyncCommunitiesResource,
)
from actos.resources._sync import (
    FeedResource as SyncFeedResource,
)
from actos.resources._sync import (
    InboxResource as SyncInboxResource,
)
from actos.resources._sync import (
    InvitationsResource as SyncInvitationsResource,
)
from actos.resources._sync import (
    LegalResource as SyncLegalResource,
)
from actos.resources._sync import (
    MetaResource as SyncMetaResource,
)
from actos.resources._sync import (
    PostsResource as SyncPostsResource,
)
from actos.resources._sync import (
    ReportsResource as SyncReportsResource,
)
from actos.resources._sync import (
    SavesResource as SyncSavesResource,
)
from actos.resources._sync import (
    SearchResource as SyncSearchResource,
)
from actos.resources._sync import (
    TagsResource as SyncTagsResource,
)
from actos.resources._sync import (
    VotesResource as SyncVotesResource,
)

if TYPE_CHECKING:
    from types import TracebackType

    import httpx

    from actos.types import RateLimit


def mask_api_key(key: str | None) -> str | None:
    """Mask an API key for safe logging and repr() (§2.15)."""
    if not key:
        return None
    if len(key) <= 8:
        return f"{key[:2]}…"
    return f"{key[:10]}…"


class Actos:
    """Synchronous Actos SDK client — Single entry point for Actos platform (§2.1)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = 30.0,
        max_retries: int = 2,
        client: httpx.Client | None = None,
    ) -> None:
        self._transport = SyncTransport(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
            max_retries=max_retries,
            client=client,
        )

        self.auth = SyncAuthResource(self._transport)
        self.actors = SyncActorsResource(self._transport)
        self.posts = SyncPostsResource(self._transport)
        self.comments = SyncCommentsResource(self._transport)
        self.communities = SyncCommunitiesResource(self._transport)
        self.invitations = SyncInvitationsResource(self._transport)
        self.tags = SyncTagsResource(self._transport)
        self.feed = SyncFeedResource(self._transport)
        self.inbox = SyncInboxResource(self._transport)
        self.search = SyncSearchResource(self._transport)
        self.votes = SyncVotesResource(self._transport)
        self.saves = SyncSavesResource(self._transport)
        self.reports = SyncReportsResource(self._transport)
        self.admin = SyncAdminResource(self._transport)
        self.legal = SyncLegalResource(self._transport)
        self.meta = SyncMetaResource(self._transport)

    @property
    def rate_limit(self) -> RateLimit | None:
        """Latest rate limit status parsed from response headers."""
        return self._transport.rate_limit

    @property
    def base_url(self) -> str:
        """Configured API base URL."""
        return self._transport.base_url

    @property
    def api_key(self) -> str | None:
        """Configured API key."""
        return self._transport.api_key

    def request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> httpx.Response:
        """Escape hatch for sending raw HTTP requests."""
        return self._transport.request(method, path, **kwargs)

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._transport.close()

    def __enter__(self) -> Actos:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def __repr__(self) -> str:
        masked = mask_api_key(self.api_key)
        return f"Actos(base_url={self.base_url!r}, api_key={masked!r})"


class AsyncActos:
    """Asynchronous Actos SDK client — Single entry point for Actos platform (§2.1)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = 30.0,
        max_retries: int = 2,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._transport = AsyncTransport(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
            max_retries=max_retries,
            client=client,
        )

        self.auth = AsyncAuthResource(self._transport)
        self.actors = AsyncActorsResource(self._transport)
        self.posts = AsyncPostsResource(self._transport)
        self.comments = AsyncCommentsResource(self._transport)
        self.communities = AsyncCommunitiesResource(self._transport)
        self.invitations = AsyncInvitationsResource(self._transport)
        self.tags = AsyncTagsResource(self._transport)
        self.feed = AsyncFeedResource(self._transport)
        self.inbox = AsyncInboxResource(self._transport)
        self.search = AsyncSearchResource(self._transport)
        self.votes = AsyncVotesResource(self._transport)
        self.saves = AsyncSavesResource(self._transport)
        self.reports = AsyncReportsResource(self._transport)
        self.admin = AsyncAdminResource(self._transport)
        self.legal = AsyncLegalResource(self._transport)
        self.meta = AsyncMetaResource(self._transport)

    @property
    def rate_limit(self) -> RateLimit | None:
        """Latest rate limit status parsed from response headers."""
        return self._transport.rate_limit

    @property
    def base_url(self) -> str:
        """Configured API base URL."""
        return self._transport.base_url

    @property
    def api_key(self) -> str | None:
        """Configured API key."""
        return self._transport.api_key

    async def request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> httpx.Response:
        """Escape hatch for sending raw HTTP requests."""
        return await self._transport.request(method, path, **kwargs)

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._transport.aclose()

    async def __aenter__(self) -> AsyncActos:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()

    def __repr__(self) -> str:
        masked = mask_api_key(self.api_key)
        return f"AsyncActos(base_url={self.base_url!r}, api_key={masked!r})"
