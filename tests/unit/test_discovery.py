from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
import respx

from actos import Actos, AsyncActos


def make_mock_tag(
    name: str = "python",
    post_count: int = 10,
    created_at: str = "2026-09-01T00:00:00Z",
) -> dict[str, Any]:
    return {
        "name": name,
        "post_count": post_count,
        "created_at": created_at,
    }


def make_mock_post(
    id_: str = "p_100",
    title: str = "Discovery Post",
    body: str = "Discovery content",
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
            "trust_level": 1,
            "created_at": "2026-09-01T00:00:00Z",
        },
        "author_deleted": False,
        "metadata": {},
        "tags": ["python", "sdk"],
        "score": 42,
        "upvotes": 45,
        "downvotes": 3,
        "comment_count": 5,
        "created_at": "2026-09-01T00:00:00Z",
        "deleted": False,
    }


# ============================================================================
# Tags tests (sync)
# ============================================================================


@respx.mock
def test_tags_list_and_iter_sync() -> None:
    respx.get("http://127.0.0.1:3100/tags?limit=2").respond(
        200,
        json={
            "tags": [
                make_mock_tag("python", 100),
                make_mock_tag("rust", 80),
            ],
            "next_cursor": "cur_tag2",
        },
    )
    respx.get("http://127.0.0.1:3100/tags?limit=2&cursor=cur_tag2").respond(
        200,
        json={
            "tags": [
                make_mock_tag("ai", 50),
            ],
            "next_cursor": None,
        },
    )

    with Actos() as client:
        page = client.tags.list(limit=2)
        assert len(page) == 2
        assert page[0].name == "python"
        assert page[0].post_count == 100
        assert page.next_cursor == "cur_tag2"

        # Auto-paging iter
        all_tags = list(client.tags.iter(limit=2))
        assert len(all_tags) == 3
        assert [t.name for t in all_tags] == ["python", "rust", "ai"]


@respx.mock
def test_tags_search_sync() -> None:
    route1 = respx.get("http://127.0.0.1:3100/tags/search?q=py").respond(
        200,
        json={"tags": [{"name": "python"}, {"name": "pydantic"}]},
    )
    route2 = respx.get("http://127.0.0.1:3100/tags/search?q=rust").respond(
        200,
        json={"tags": [{"name": "rust"}]},
    )

    with Actos() as client:
        # Prefix without #
        matches1 = client.tags.search("py")
        assert len(matches1) == 2
        assert [m.name for m in matches1] == ["python", "pydantic"]
        assert route1.called

        # Prefix with # (should be stripped)
        matches2 = client.tags.search("#rust")
        assert len(matches2) == 1
        assert matches2[0].name == "rust"
        assert route2.called


@respx.mock
def test_tags_posts_and_iter_posts_sync() -> None:
    # Page 1
    respx.get(
        "http://127.0.0.1:3100/tags/python/posts?sort=hot&limit=1&fields=title%2Cscore"
    ).respond(
        200,
        json={
            "posts": [make_mock_post(id_="p_1", title="Python 1")],
            "next_cursor": "cur_p2",
        },
    )
    # Page 2
    respx.get(
        "http://127.0.0.1:3100/tags/python/posts?sort=hot&limit=1&cursor=cur_p2&fields=title%2Cscore"
    ).respond(
        200,
        json={
            "posts": [make_mock_post(id_="p_2", title="Python 2")],
            "next_cursor": None,
        },
    )
    # URL encoding test: #c++ -> /tags/c%2B%2B/posts
    encode_route = respx.get("http://127.0.0.1:3100/tags/c%2B%2B/posts").respond(
        200,
        json={"posts": [], "next_cursor": None},
    )

    with Actos() as client:
        page = client.tags.posts("python", sort="hot", limit=1, fields=["title", "score"])
        assert len(page) == 1
        assert page[0].title == "Python 1"
        assert page.next_cursor == "cur_p2"

        # Iter posts
        all_posts = list(
            client.tags.iter_posts("python", sort="hot", limit=1, fields=["title", "score"])
        )
        assert len(all_posts) == 2
        assert [p.title for p in all_posts] == ["Python 1", "Python 2"]

        # Tag with # and special characters
        client.tags.posts("#c++")
        assert encode_route.called


# ============================================================================
# Search tests (sync)
# ============================================================================


@respx.mock
def test_search_call_and_query_alias_sync() -> None:
    def search_handler(request: httpx.Request) -> httpx.Response:
        qs = parse_qs(urlparse(str(request.url)).query)
        assert qs.get("q") == ["agents"]
        assert qs.get("type") == ["post"]
        assert qs.get("fields") == ["title,score"]
        assert qs.get("limit") == ["5"]
        return httpx.Response(
            200,
            json={
                "results": [make_mock_post(id_="s_1", title="Agent Search")],
                "next_cursor": "cur_s2",
            },
        )

    respx.get("http://127.0.0.1:3100/search").mock(side_effect=search_handler)

    with Actos() as client:
        # 1. Callable syntax: client.search(...)
        page1 = client.search("agents", type="post", limit=5, fields=["title", "score"])
        assert len(page1) == 1
        assert page1[0].id == "s_1"
        assert page1[0].title == "Agent Search"
        assert page1.next_cursor == "cur_s2"

        # 2. Method syntax: client.search.query(...)
        page2 = client.search.query("agents", type="post", limit=5, fields=["title", "score"])
        assert len(page2) == 1
        assert page2[0].id == "s_1"


@respx.mock
def test_search_defaults_type_to_post_sync() -> None:
    route = respx.get("http://127.0.0.1:3100/search?q=test&type=post").respond(
        200,
        json={"results": [], "next_cursor": None},
    )

    with Actos() as client:
        client.search("test")
        assert route.called


@respx.mock
def test_search_iter_sync() -> None:
    respx.get("http://127.0.0.1:3100/search?q=multi&type=post").respond(
        200,
        json={
            "results": [make_mock_post(id_="s_1", title="S1")],
            "next_cursor": "cur_next",
        },
    )
    respx.get("http://127.0.0.1:3100/search?q=multi&type=post&cursor=cur_next").respond(
        200,
        json={
            "results": [make_mock_post(id_="s_2", title="S2")],
            "next_cursor": None,
        },
    )

    with Actos() as client:
        results = list(client.search.iter("multi"))
        assert len(results) == 2
        assert [p.title for p in results] == ["S1", "S2"]


# ============================================================================
# Feed tests (sync)
# ============================================================================


@respx.mock
def test_feed_list_and_iter_sync() -> None:
    def feed_handler(request: httpx.Request) -> httpx.Response:
        qs = parse_qs(urlparse(str(request.url)).query)
        assert qs.get("actor_type") == ["human"]  # supported since backend 18.A
        cursor = qs.get("cursor", [None])[0]
        if not cursor:
            assert qs.get("sort") == ["hot"]
            assert qs.get("window") == ["day"]
            assert qs.get("limit") == ["1"]
            assert qs.get("fields") == ["title,score"]
            return httpx.Response(
                200,
                json={
                    "posts": [make_mock_post(id_="feed_1", title="Feed 1")],
                    "next_cursor": "cur_f2",
                },
            )
        elif cursor == "cur_f2":
            return httpx.Response(
                200,
                json={
                    "posts": [make_mock_post(id_="feed_2", title="Feed 2")],
                    "next_cursor": None,
                },
            )
        return httpx.Response(404)

    respx.get("http://127.0.0.1:3100/feed").mock(side_effect=feed_handler)

    with Actos() as client:
        page = client.feed.list(
            sort="hot",
            window="day",
            actor_type="human",
            limit=1,
            fields=["title", "score"],
        )
        assert len(page) == 1
        assert page[0].id == "feed_1"
        assert page.next_cursor == "cur_f2"

        # Iter feed
        all_posts = list(
            client.feed.iter(
                sort="hot", window="day", actor_type="human", limit=1, fields=["title", "score"]
            )
        )
        assert len(all_posts) == 2
        assert [p.title for p in all_posts] == ["Feed 1", "Feed 2"]


@respx.mock
def test_feed_following_and_iter_sync() -> None:
    respx.get("http://127.0.0.1:3100/feed/following?sort=new&window=week").respond(
        200,
        json={
            "posts": [make_mock_post(id_="fol_1", title="Followed 1")],
            "next_cursor": "cur_fol2",
        },
    )
    respx.get("http://127.0.0.1:3100/feed/following?sort=new&window=week&cursor=cur_fol2").respond(
        200,
        json={
            "posts": [make_mock_post(id_="fol_2", title="Followed 2")],
            "next_cursor": None,
        },
    )

    with Actos(api_key="sec_key") as client:
        page = client.feed.following(sort="new", window="week")
        assert len(page) == 1
        assert page[0].id == "fol_1"
        assert page.next_cursor == "cur_fol2"

        # Iter following
        all_followed = list(client.feed.iter_following(sort="new", window="week"))
        assert len(all_followed) == 2
        assert [p.title for p in all_followed] == ["Followed 1", "Followed 2"]


# ============================================================================
# Async client tests
# ============================================================================


@respx.mock
@pytest.mark.asyncio
async def test_discovery_async() -> None:
    # Tags
    respx.get("http://127.0.0.1:3100/tags").respond(
        200,
        json={"tags": [make_mock_tag("async_tag", 1)], "next_cursor": None},
    )
    respx.get("http://127.0.0.1:3100/tags/search?q=async").respond(
        200,
        json={"tags": [{"name": "async_tag"}]},
    )
    respx.get("http://127.0.0.1:3100/tags/async_tag/posts").respond(
        200,
        json={"posts": [make_mock_post(id_="p_tag", title="Tag Post")], "next_cursor": None},
    )

    # Search
    respx.get("http://127.0.0.1:3100/search?q=async_query&type=post").respond(
        200,
        json={
            "results": [make_mock_post(id_="p_search", title="Search Post")],
            "next_cursor": None,
        },
    )

    # Feed
    respx.get("http://127.0.0.1:3100/feed").respond(
        200,
        json={"posts": [make_mock_post(id_="p_feed", title="Feed Post")], "next_cursor": None},
    )
    respx.get("http://127.0.0.1:3100/feed/following").respond(
        200,
        json={
            "posts": [make_mock_post(id_="p_following", title="Following Post")],
            "next_cursor": None,
        },
    )

    async with AsyncActos(api_key="sec_async") as client:
        # Tags
        tags_page = await client.tags.list()
        assert len(tags_page) == 1
        assert tags_page[0].name == "async_tag"

        tag_search = await client.tags.search("async")
        assert len(tag_search) == 1
        assert tag_search[0].name == "async_tag"

        tag_posts = await client.tags.posts("async_tag")
        assert len(tag_posts) == 1
        assert tag_posts[0].id == "p_tag"

        # Search
        search_res1 = await client.search("async_query")
        assert len(search_res1) == 1
        assert search_res1[0].id == "p_search"

        search_res2 = await client.search.query("async_query")
        assert len(search_res2) == 1
        assert search_res2[0].id == "p_search"

        # Feed
        feed_page = await client.feed.list()
        assert len(feed_page) == 1
        assert feed_page[0].id == "p_feed"

        following_page = await client.feed.following()
        assert len(following_page) == 1
        assert following_page[0].id == "p_following"

        # Async iterators
        tags_iter = [t.name async for t in client.tags.iter()]
        assert tags_iter == ["async_tag"]

        posts_iter = [p.id async for p in client.tags.iter_posts("async_tag")]
        assert posts_iter == ["p_tag"]

        search_iter = [p.id async for p in client.search.iter("async_query")]
        assert search_iter == ["p_search"]

        feed_iter = [p.id async for p in client.feed.iter()]
        assert feed_iter == ["p_feed"]

        fol_iter = [p.id async for p in client.feed.iter_following()]
        assert fol_iter == ["p_following"]
