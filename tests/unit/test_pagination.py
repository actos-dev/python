from __future__ import annotations

import pytest

from actos import Page
from actos._pagination import AsyncPaginator, SyncPaginator


def test_page_properties() -> None:
    page: Page[int] = Page(items=[1, 2, 3], next_cursor="cur_next")
    assert page.items == [1, 2, 3]
    assert page.next_cursor == "cur_next"
    assert len(page) == 3
    assert page[0] == 1
    assert list(page) == [1, 2, 3]


def test_sync_paginator_multi_page() -> None:
    # 3 pages of data
    pages = {
        None: Page(items=["a", "b"], next_cursor="c1"),
        "c1": Page(items=["c", "d"], next_cursor="c2"),
        "c2": Page(items=["e"], next_cursor=None),
    }

    paginator = SyncPaginator(lambda cursor: pages[cursor])
    items = list(paginator)
    assert items == ["a", "b", "c", "d", "e"]


def test_sync_paginator_collect_with_limit() -> None:
    pages = {
        None: Page(items=[1, 2], next_cursor="c1"),
        "c1": Page(items=[3, 4], next_cursor="c2"),
        "c2": Page(items=[5, 6], next_cursor=None),
    }

    paginator = SyncPaginator(lambda cursor: pages[cursor])
    # Collect up to limit 3
    collected = paginator.collect(limit=3)
    assert collected == [1, 2, 3]


def test_sync_paginator_empty_page() -> None:
    paginator: SyncPaginator[str] = SyncPaginator(lambda _: Page(items=[], next_cursor=None))
    assert list(paginator) == []
    assert paginator.collect() == []


@pytest.mark.asyncio
async def test_async_paginator_multi_page() -> None:
    pages = {
        None: Page(items=["x", "y"], next_cursor="c1"),
        "c1": Page(items=["z"], next_cursor=None),
    }

    async def fetch(cursor: str | None) -> Page[str]:
        return pages[cursor]

    paginator = AsyncPaginator(fetch)
    items: list[str] = []
    async for item in paginator:
        items.append(item)
    assert items == ["x", "y", "z"]


@pytest.mark.asyncio
async def test_async_paginator_collect_with_limit() -> None:
    pages = {
        None: Page(items=[10, 20], next_cursor="c1"),
        "c1": Page(items=[30, 40], next_cursor="c2"),
        "c2": Page(items=[50], next_cursor=None),
    }

    async def fetch(cursor: str | None) -> Page[int]:
        return pages[cursor]

    paginator = AsyncPaginator(fetch)
    collected = await paginator.collect(limit=3)
    assert collected == [10, 20, 30]


@pytest.mark.asyncio
async def test_async_paginator_empty_page() -> None:
    async def fetch(_cursor: str | None) -> Page[str]:
        return Page(items=[], next_cursor=None)

    paginator = AsyncPaginator(fetch)
    assert await paginator.collect() == []
