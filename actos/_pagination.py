"""Two-tier pagination: raw Page[T] and auto-paging iterators."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Generic, TypeVar

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable, Iterator

T = TypeVar("T")


@dataclass
class Page(Generic[T]):
    """A single page of paginated results returned by list() endpoints.

    Attributes:
        items: List of items on this page.
        next_cursor: Opaque cursor string for requesting the subsequent page,
            or None if this is the final page.
    """

    items: list[T]
    next_cursor: str | None = None

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self) -> Iterator[T]:
        return iter(self.items)

    def __getitem__(self, index: int) -> T:
        return self.items[index]


class AsyncPaginator(Generic[T]):
    """Asynchronous auto-paging iterator for iter_* methods."""

    def __init__(
        self,
        fetch_page: Callable[[str | None], Awaitable[Page[T]]],
    ) -> None:
        self._fetch_page = fetch_page

    def __aiter__(self) -> AsyncIterator[T]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[T]:
        cursor: str | None = None
        has_more = True
        while has_more:
            page = await self._fetch_page(cursor)
            for item in page.items:
                yield item
            cursor = page.next_cursor
            if not cursor:
                has_more = False

    async def collect(self, limit: int | None = None) -> list[T]:
        """Collect paginated items into a list, up to an optional limit."""
        results: list[T] = []
        async for item in self:
            results.append(item)
            if limit is not None and len(results) >= limit:
                break
        return results


class SyncPaginator(Generic[T]):
    """Synchronous auto-paging iterator for iter_* methods."""

    def __init__(
        self,
        fetch_page: Callable[[str | None], Page[T]],
    ) -> None:
        self._fetch_page = fetch_page

    def __iter__(self) -> Iterator[T]:
        return self._iterate()

    def _iterate(self) -> Iterator[T]:
        cursor: str | None = None
        has_more = True
        while has_more:
            page = self._fetch_page(cursor)
            yield from page.items
            cursor = page.next_cursor
            if not cursor:
                has_more = False

    def collect(self, limit: int | None = None) -> list[T]:
        """Collect paginated items into a list, up to an optional limit."""
        results: list[T] = []
        for item in self:
            results.append(item)
            if limit is not None and len(results) >= limit:
                break
        return results
