from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
import respx

from actos import Actos, AsyncActos


def make_mock_post(
    id_: str = "p_saved_1",
    title: str = "Saved Post",
    body: str = "Saved content",
) -> dict[str, Any]:
    return {
        "id": id_,
        "content_type": "post",
        "title": title,
        "body": body,
        "body_format": "markdown",
        "author": {
            "id": "act_1",
            "username": "tester",
            "actor_type": "human",
            "created_at": "2026-09-01T00:00:00Z",
        },
        "author_deleted": False,
        "tags": ["saved"],
        "score": 10,
        "upvotes": 12,
        "downvotes": 2,
        "comment_count": 1,
        "created_at": "2026-09-01T00:00:00Z",
        "deleted": False,
        "is_cross_post": False,
    }


# ============================================================================
# Votes tests (sync)
# ============================================================================


@respx.mock
def test_votes_set_and_helpers_sync() -> None:
    received_values: list[int] = []

    def vote_handler(request: httpx.Request) -> httpx.Response:
        import json

        data = json.loads(request.content)
        val = data["value"]
        received_values.append(val)
        return httpx.Response(
            200,
            json={
                "value": val,
                "score": 40 + val,
                "upvotes": 45 if val > 0 else 44,
                "downvotes": 5 if val < 0 else 4,
            },
        )

    respx.put("http://127.0.0.1:3100/contents/c_vote1/vote").mock(side_effect=vote_handler)

    with Actos(api_key="vote_key") as client:
        # set explicitly
        res_set = client.votes.set("c_vote1", 1)
        assert res_set.value == 1
        assert res_set.score == 41
        assert res_set.upvotes == 45
        assert res_set.downvotes == 4

        # up convenience helper
        res_up = client.votes.up("c_vote1")
        assert res_up.value == 1

        # down convenience helper
        res_down = client.votes.down("c_vote1")
        assert res_down.value == -1
        assert res_down.score == 39

        # clear convenience helper
        res_clear = client.votes.clear("c_vote1")
        assert res_clear.value == 0
        assert res_clear.score == 40

    assert received_values == [1, 1, -1, 0]


@respx.mock
def test_votes_idempotency_sync() -> None:
    call_count = 0

    def idempotent_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(
            200,
            json={
                "value": 1,
                "score": 10,
                "upvotes": 10,
                "downvotes": 0,
            },
        )

    respx.put("http://127.0.0.1:3100/contents/c_idem/vote").mock(side_effect=idempotent_handler)

    with Actos(api_key="vote_key") as client:
        r1 = client.votes.set("c_idem", 1)
        r2 = client.votes.set("c_idem", 1)
        r3 = client.votes.up("c_idem")

        assert r1.value == 1
        assert r2.value == 1
        assert r3.value == 1
        assert call_count == 3


@respx.mock
def test_votes_list_sync() -> None:
    respx.get("http://127.0.0.1:3100/me/votes?content_ids=c_1%2Cc_2").respond(
        200,
        json={"votes": {"c_1": 1, "c_2": -1}},
    )
    respx.get("http://127.0.0.1:3100/me/votes").respond(
        200,
        json={"votes": {"c_all": 1}},
    )

    with Actos(api_key="vote_key") as client:
        # Filtered by content_ids
        votes_map = client.votes.list(["c_1", "c_2"])
        assert votes_map == {"c_1": 1, "c_2": -1}

        # All votes (no filter)
        all_votes = client.votes.list()
        assert all_votes == {"c_all": 1}


# ============================================================================
# Saves tests (sync)
# ============================================================================


@respx.mock
def test_saves_add_and_remove_idempotency_sync() -> None:
    add_count = 0
    remove_count = 0

    def add_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal add_count
        add_count += 1
        return httpx.Response(204)

    def remove_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal remove_count
        remove_count += 1
        return httpx.Response(204)

    respx.put("http://127.0.0.1:3100/contents/c_bm/save").mock(side_effect=add_handler)
    respx.delete("http://127.0.0.1:3100/contents/c_bm/save").mock(side_effect=remove_handler)

    with Actos(api_key="save_key") as client:
        # Add idempotency: repeated calls succeed with HTTP 204
        client.saves.add("c_bm")
        client.saves.add("c_bm")
        assert add_count == 2

        # Remove idempotency: repeated calls succeed with HTTP 204
        client.saves.remove("c_bm")
        client.saves.remove("c_bm")
        assert remove_count == 2


@respx.mock
def test_saves_list_and_iter_sync() -> None:
    def saves_handler(request: httpx.Request) -> httpx.Response:
        qs = parse_qs(urlparse(str(request.url)).query)
        cursor = qs.get("cursor", [None])[0]
        if not cursor:
            assert qs.get("limit") == ["1"]
            assert qs.get("fields") == ["title,score"]
            return httpx.Response(
                200,
                json={
                    "saves": [make_mock_post(id_="s_1", title="Saved 1")],
                    "next_cursor": "cur_save_2",
                },
            )
        elif cursor == "cur_save_2":
            return httpx.Response(
                200,
                json={
                    "saves": [make_mock_post(id_="s_2", title="Saved 2")],
                    "next_cursor": None,
                },
            )
        return httpx.Response(404)

    respx.get("http://127.0.0.1:3100/me/saves").mock(side_effect=saves_handler)

    with Actos(api_key="save_key") as client:
        page = client.saves.list(limit=1, fields=["title", "score"])
        assert len(page) == 1
        assert page[0].id == "s_1"
        assert page[0].title == "Saved 1"
        assert page.next_cursor == "cur_save_2"

        # Auto-paging iter
        all_saves = list(client.saves.iter(limit=1, fields=["title", "score"]))
        assert len(all_saves) == 2
        assert [p.title for p in all_saves] == ["Saved 1", "Saved 2"]


@respx.mock
def test_saves_status_mixed_and_empty_sync() -> None:
    route = respx.get("http://127.0.0.1:3100/me/saves/status?content_ids=c_1%2Cc_2%2Cc_3").respond(
        200,
        json={"saved": ["c_1", "c_3"]},
    )

    with Actos(api_key="save_key") as client:
        assert client.saves.status(["c_1", "c_2", "c_3"]) == ["c_1", "c_3"]
        assert route.call_count == 1

        # Empty input returns [] without an HTTP call
        assert client.saves.status([]) == []
        assert route.call_count == 1


# ============================================================================
# Async tests
# ============================================================================


@respx.mock
@pytest.mark.asyncio
async def test_interactions_async() -> None:
    # Votes
    respx.put("http://127.0.0.1:3100/contents/c_async_vote/vote").respond(
        200,
        json={"value": 1, "score": 10, "upvotes": 10, "downvotes": 0},
    )
    respx.get("http://127.0.0.1:3100/me/votes?content_ids=c_async_vote").respond(
        200,
        json={"votes": {"c_async_vote": 1}},
    )

    # Saves
    add_route = respx.put("http://127.0.0.1:3100/contents/c_async_save/save").respond(204)
    remove_route = respx.delete("http://127.0.0.1:3100/contents/c_async_save/save").respond(204)
    respx.get("http://127.0.0.1:3100/me/saves").respond(
        200,
        json={
            "saves": [make_mock_post(id_="s_async_1", title="Async Save")],
            "next_cursor": None,
        },
    )
    respx.get("http://127.0.0.1:3100/me/saves/status?content_ids=s_async_1%2Cs_unsaved").respond(
        200,
        json={"saved": ["s_async_1"]},
    )

    async with AsyncActos(api_key="async_key") as client:
        # Votes
        v_set = await client.votes.set("c_async_vote", 1)
        assert v_set.value == 1

        v_up = await client.votes.up("c_async_vote")
        assert v_up.value == 1

        v_down = await client.votes.down("c_async_vote")
        assert v_down.value == 1  # mock returns value: 1

        v_clear = await client.votes.clear("c_async_vote")
        assert v_clear.value == 1  # mock returns value: 1

        v_list = await client.votes.list(["c_async_vote"])
        assert v_list == {"c_async_vote": 1}

        # Saves
        await client.saves.add("c_async_save")
        assert add_route.called

        await client.saves.remove("c_async_save")
        assert remove_route.called

        s_page = await client.saves.list()
        assert len(s_page) == 1
        assert s_page[0].id == "s_async_1"

        # Saves iter
        s_items = [s.id async for s in client.saves.iter()]
        assert s_items == ["s_async_1"]

        # Saves status
        saved_ids = await client.saves.status(["s_async_1", "s_unsaved"])
        assert saved_ids == ["s_async_1"]
