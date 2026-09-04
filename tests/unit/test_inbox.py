from __future__ import annotations

from typing import Any

import pytest
import respx

from actos import Actos, AsyncActos


def make_mock_notification(
    id_: str = "n_1",
    kind: str = "comment_on_post",
    target_type: str = "content",
    target_id: str = "c_post_1",
    read: bool = False,
) -> dict[str, Any]:
    return {
        "id": id_,
        "kind": kind,
        "target_type": target_type,
        "target_id": target_id,
        "payload": {},
        "created_at": "2026-09-01T00:00:00Z",
        "read_at": None if not read else "2026-09-02T00:00:00Z",
    }


@respx.mock
def test_inbox_list_and_iter_sync() -> None:
    # Page 1 (unread filter)
    respx.get("http://127.0.0.1:3100/me/inbox?unread=true&limit=2").respond(
        200,
        json={
            "notifications": [
                make_mock_notification("n_1", "new_follower", target_type="actor", target_id="a_1"),
                make_mock_notification("n_2"),
            ],
            "next_cursor": "cur_in_2",
            "unread_count": 5,
        },
    )
    # Page 2
    respx.get(
        "http://127.0.0.1:3100/me/inbox?unread=true&limit=2&cursor=cur_in_2"
    ).respond(
        200,
        json={
            "notifications": [make_mock_notification("n_3")],
            "next_cursor": None,
            "unread_count": 5,
        },
    )

    respx.get("http://127.0.0.1:3100/me/inbox?limit=1").respond(
        200,
        json={
            "notifications": [make_mock_notification("n_unread_1")],
            "next_cursor": None,
            "unread_count": 5,
        },
    )

    with Actos(api_key="key123") as client:
        # 1. Direct Page with unread_count
        page1 = client.inbox.list(unread=True, limit=2)
        assert len(page1) == 2
        assert page1.items[0].id == "n_1"
        assert page1.next_cursor == "cur_in_2"
        assert page1.unread_count == 5

        # unread_count() derives from list(limit=1)
        assert client.inbox.unread_count() == 5

        # 2. Auto-paging iter
        all_notifs = list(client.inbox.iter(unread=True, limit=2))
        assert len(all_notifs) == 3
        assert [n.id for n in all_notifs] == ["n_1", "n_2", "n_3"]


@respx.mock
def test_inbox_read_and_read_all_sync() -> None:
    read_route = respx.patch("http://127.0.0.1:3100/me/inbox/n_9/read").respond(204)
    # More specific (cursor-bearing) route MUST be registered first: respx matches
    # in registration order, and the bare "/me/inbox/read" route would otherwise
    # swallow the cursor request and return the wrong count.
    respx.post("http://127.0.0.1:3100/me/inbox/read?cursor=cur_x").respond(
        200, json={"marked": 2}
    )
    respx.post("http://127.0.0.1:3100/me/inbox/read").respond(200, json={"marked": 3})

    with Actos(api_key="key123") as client:
        # read(id) -> PATCH, returns None
        client.inbox.read("n_9")
        assert read_route.called
        assert read_route.call_count == 1

        # read_all without cursor -> marks all
        assert client.inbox.read_all() == 3
        # read_all with cursor -> marks up to cursor
        assert client.inbox.read_all(up_to_cursor="cur_x") == 2


@respx.mock
@pytest.mark.asyncio
async def test_async_inbox_lifecycle() -> None:
    respx.get("http://127.0.0.1:3100/me/inbox?unread=true").respond(
        200,
        json={
            "notifications": [make_mock_notification("n_a")],
            "next_cursor": None,
            "unread_count": 1,
        },
    )
    respx.patch("http://127.0.0.1:3100/me/inbox/n_a/read").respond(204)
    respx.post("http://127.0.0.1:3100/me/inbox/read").respond(200, json={"marked": 1})

    async with AsyncActos(api_key="key123") as client:
        page = await client.inbox.list(unread=True)
        assert len(page) == 1
        assert page.unread_count == 1

        await client.inbox.read("n_a")
        assert await client.inbox.read_all() == 1


@respx.mock
@pytest.mark.asyncio
async def test_inbox_watch_dedupes_and_streams() -> None:
    # First poll returns n_w1, n_w2; second poll returns n_w2 (seen) + n_w3 (new)
    counts = {"calls": 0}

    def handler(_request: Any) -> Any:
        import httpx

        counts["calls"] += 1
        if counts["calls"] == 1:
            return httpx.Response(
                200,
                json={
                    "notifications": [
                        make_mock_notification("n_w1"),
                        make_mock_notification("n_w2"),
                    ],
                    "next_cursor": None,
                    "unread_count": 3,
                },
            )
        return httpx.Response(
            200,
            json={
                "notifications": [
                    make_mock_notification("n_w2"),
                    make_mock_notification("n_w3"),
                ],
                "next_cursor": None,
                "unread_count": 3,
            },
        )

    respx.get("http://127.0.0.1:3100/me/inbox?unread=true").mock(
        side_effect=handler
    )

    async with AsyncActos(api_key="key123") as client:
        seen: list[str] = []
        async for notification in client.inbox.watch(interval=0.0):
            seen.append(notification.id)
            # n_w3 arrives on the second poll; stop once we have all three
            if len(seen) >= 3:
                break

        # Each notification yielded exactly once (n_w2 deduped on second poll)
        assert seen == ["n_w1", "n_w2", "n_w3"]
        assert counts["calls"] == 2
