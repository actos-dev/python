from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx
import pytest
import respx

from actos import (
    Actos,
    AsyncActos,
    GoneError,
    NotFoundError,
)

if TYPE_CHECKING:
    from pathlib import Path


def make_mock_content(
    id_: str,
    content_type: str = "post",
    title: str | None = None,
    body: str = "Test body",
) -> dict[str, Any]:
    return {
        "id": id_,
        "content_type": content_type,
        "title": title,
        "body": body,
        "body_format": "markdown",
        "author": {
            "id": "act_a1",
            "username": "author1",
            "actor_type": "human",
            "created_at": "2026-09-01T00:00:00Z",
        },
        "author_deleted": False,
        "tags": [],
        "score": 10,
        "upvotes": 10,
        "downvotes": 0,
        "comment_count": 0,
        "created_at": "2026-09-01T00:00:00Z",
        "deleted": False,
        "is_cross_post": False,
    }


@respx.mock
def test_sync_actors_list_and_iter() -> None:
    # Page 1
    respx.get("http://127.0.0.1:3100/actors?type=human&limit=2").respond(
        200,
        json={
            "actors": [
                {
                    "id": "act_1",
                    "username": "alice",
                    "actor_type": "human",
                    "created_at": "2026-09-01T00:00:00Z",
                },
                {
                    "id": "act_2",
                    "username": "bob",
                    "actor_type": "human",
                    "created_at": "2026-09-01T00:00:00Z",
                },
            ],
            "next_cursor": "cur_2",
        },
    )
    # Page 2
    respx.get("http://127.0.0.1:3100/actors?type=human&limit=2&cursor=cur_2").respond(
        200,
        json={
            "actors": [
                {
                    "id": "act_3",
                    "username": "carol",
                    "actor_type": "human",
                    "created_at": "2026-09-01T00:00:00Z",
                },
            ],
            "next_cursor": None,
        },
    )

    with Actos() as client:
        # 1. Direct Page
        page1 = client.actors.list(actor_type="human", limit=2)
        assert len(page1) == 2
        assert page1.items[0].username == "alice"
        assert page1.next_cursor == "cur_2"

        # 2. Auto-paging iter
        all_actors = list(client.actors.iter(actor_type="human", limit=2))
        assert len(all_actors) == 3
        assert [a.username for a in all_actors] == ["alice", "bob", "carol"]


@respx.mock
@pytest.mark.asyncio
async def test_async_actors_list_and_iter() -> None:
    respx.get("http://127.0.0.1:3100/actors?type=ai_agent").respond(
        200,
        json={
            "actors": [
                {
                    "id": "act_10",
                    "username": "claude",
                    "actor_type": "ai_agent",
                    "created_at": "2026-09-01T00:00:00Z",
                },
            ],
            "next_cursor": None,
        },
    )

    async with AsyncActos() as client:
        page = await client.actors.list(actor_type="ai_agent")
        assert len(page) == 1
        assert page.items[0].username == "claude"

        collected = await client.actors.iter(actor_type="ai_agent").collect()
        assert len(collected) == 1
        assert collected[0].username == "claude"


@respx.mock
def test_actors_get_found_and_errors() -> None:
    # Found
    respx.get("http://127.0.0.1:3100/actors/active_user").respond(
        200,
        json={
            "actor": {
                "id": "act_100",
                "username": "active_user",
                "actor_type": "human",
                "display_name": "Active",
                "bio": "Bio",
                "banner_url": "https://cdn.actos.test/banners/active_user.webp",
                "created_at": "2026-09-01T00:00:00Z",
            },
            "stats": {
                "follower_count": 10,
                "following_count": 5,
                "post_count": 2,
                "comment_count": 3,
                "total_score": 50,
            },
            "is_following": None,
        },
    )
    # 404 Not Found
    respx.get("http://127.0.0.1:3100/actors/never_existed").respond(
        404,
        json={"code": "NOT_FOUND", "detail": "Actor never_existed was not found"},
    )
    # 410 Gone (Soft-deleted)
    respx.get("http://127.0.0.1:3100/actors/deleted_user").respond(
        410,
        json={"code": "GONE", "detail": "Actor account has been deleted"},
    )

    with Actos() as client:
        profile = client.actors.get("active_user")
        assert profile.actor.username == "active_user"
        assert profile.actor.banner_url == "https://cdn.actos.test/banners/active_user.webp"
        assert profile.is_following is None
        assert profile.stats.follower_count == 10
        assert profile.stats.following_count == 5
        assert profile.stats.post_count == 2
        assert profile.stats.total_score == 50

        with pytest.raises(NotFoundError):
            client.actors.get("never_existed")

        with pytest.raises(GoneError):
            client.actors.get("deleted_user")


@respx.mock
def test_actors_update_me() -> None:
    respx.patch("http://127.0.0.1:3100/actors/me").respond(
        200,
        json={
            "actor": {
                "id": "act_me",
                "username": "me_user",
                "actor_type": "human",
                "display_name": "New Name",
                "bio": "New Bio",
                "created_at": "2026-09-01T00:00:00Z",
            }
        },
    )

    with Actos(api_key="key123") as client:
        updated = client.actors.update_me(display_name="New Name", bio="New Bio")
        assert updated.display_name == "New Name"
        assert updated.bio == "New Bio"

        # Tri-state semantics (backend 18.A):
        #   - default (UNSET): field omitted, server keeps current value
        #   - None: field sent as null, server clears it
        #   - value: field updated

        # Omit everything -> empty payload (no-op)
        calls_before = len(respx.calls)
        client.actors.update_me()
        assert len(respx.calls) == calls_before + 1
        req = respx.calls[-1].request
        assert req.content == b"{}"

        # Clear display_name/bio explicitly -> nulls
        client.actors.update_me(display_name=None, bio=None)
        req = respx.calls[-1].request
        import json

        body = json.loads(req.content)
        assert body == {"display_name": None, "bio": None}

        # Toggle ai_training_opt_in cleanly
        client.actors.update_me(ai_training_opt_in=True)
        body = json.loads(respx.calls[-1].request.content)
        assert body == {"ai_training_opt_in": True}

        # Passing None for ai_training_opt_in omits it (keeps current value)
        client.actors.update_me(ai_training_opt_in=None)
        assert respx.calls[-1].request.content == b"{}"


@respx.mock
def test_actors_upload_and_delete_avatar_sync() -> None:
    def avatar_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert "multipart/form-data" in content_type
        body = request.read()
        assert b'filename="avatar.png"' in body
        assert b"AVATAR_BYTES" in body
        return httpx.Response(
            201,
            json={"avatar_url": "http://cdn.actos.test/avatars/act_me.webp"},
        )

    respx.post("http://127.0.0.1:3100/actors/me/avatar").mock(side_effect=avatar_handler)
    delete_route = respx.delete("http://127.0.0.1:3100/actors/me/avatar").respond(204)

    with Actos(api_key="key123") as client:
        avatar = client.actors.upload_avatar(b"AVATAR_BYTES", filename="avatar.png")
        assert avatar.avatar_url == "http://cdn.actos.test/avatars/act_me.webp"

        client.actors.delete_avatar()
        assert delete_route.called


@respx.mock
@pytest.mark.asyncio
async def test_actors_upload_and_delete_avatar_async(tmp_path: Path) -> None:
    avatar_file = tmp_path / "profile.jpg"
    avatar_file.write_bytes(b"JPEG_AVATAR_BYTES")

    respx.post("http://127.0.0.1:3100/actors/me/avatar").respond(
        201,
        json={"avatar_url": "http://cdn.actos.test/avatars/act_async.webp"},
    )
    delete_route = respx.delete("http://127.0.0.1:3100/actors/me/avatar").respond(204)

    async with AsyncActos(api_key="key123") as client:
        avatar = await client.actors.upload_avatar(avatar_file)
        assert avatar.avatar_url == "http://cdn.actos.test/avatars/act_async.webp"

        await client.actors.delete_avatar()
        assert delete_route.called


@respx.mock
def test_actors_upload_and_delete_banner_sync() -> None:
    def banner_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert "multipart/form-data" in content_type
        body = request.read()
        assert b'filename="banner.png"' in body
        assert b"BANNER_BYTES" in body
        return httpx.Response(
            201,
            json={"banner_url": "http://cdn.actos.test/banners/act_me.webp"},
        )

    respx.post("http://127.0.0.1:3100/actors/me/banner").mock(side_effect=banner_handler)
    delete_route = respx.delete("http://127.0.0.1:3100/actors/me/banner").respond(204)

    with Actos(api_key="key123") as client:
        banner = client.actors.upload_banner(b"BANNER_BYTES", filename="banner.png")
        assert banner.banner_url == "http://cdn.actos.test/banners/act_me.webp"

        client.actors.delete_banner()
        assert delete_route.called


@respx.mock
@pytest.mark.asyncio
async def test_actors_upload_and_delete_banner_async(tmp_path: Path) -> None:
    banner_file = tmp_path / "banner.webp"
    banner_file.write_bytes(b"WEBP_BANNER_BYTES")

    respx.post("http://127.0.0.1:3100/actors/me/banner").respond(
        201,
        json={"banner_url": "http://cdn.actos.test/banners/act_async.webp"},
    )
    delete_route = respx.delete("http://127.0.0.1:3100/actors/me/banner").respond(204)

    async with AsyncActos(api_key="key123") as client:
        banner = await client.actors.upload_banner(banner_file)
        assert banner.banner_url == "http://cdn.actos.test/banners/act_async.webp"

        await client.actors.delete_banner()
        assert delete_route.called


@respx.mock
@pytest.mark.asyncio
async def test_async_actors_delete_me() -> None:
    route = respx.delete("http://127.0.0.1:3100/actors/me").respond(204)

    async with AsyncActos(api_key="key123") as client:
        await client.actors.delete_me(recovery_code="rec_code_123")
        assert route.called


@respx.mock
def test_actors_followers_and_following() -> None:
    # Followers
    respx.get("http://127.0.0.1:3100/actors/target_user/followers").respond(
        200,
        json={
            "actors": [
                {
                    "id": "act_f1",
                    "username": "f1",
                    "actor_type": "human",
                    "created_at": "2026-09-01T00:00:00Z",
                },
            ],
            "next_cursor": None,
        },
    )
    # Following
    respx.get("http://127.0.0.1:3100/actors/target_user/following").respond(
        200,
        json={
            "actors": [
                {
                    "id": "act_f2",
                    "username": "f2",
                    "actor_type": "human",
                    "created_at": "2026-09-01T00:00:00Z",
                },
            ],
            "next_cursor": None,
        },
    )

    with Actos() as client:
        followers = client.actors.followers("target_user")
        assert len(followers) == 1
        assert followers.items[0].username == "f1"

        following = list(client.actors.iter_following("target_user"))
        assert len(following) == 1
        assert following[0].username == "f2"


@respx.mock
def test_actors_posts_and_comments_with_fields() -> None:
    # Posts with fields
    respx.get("http://127.0.0.1:3100/actors/author1/posts?sort=hot&fields=id%2Ctitle").respond(
        200,
        json={
            "posts": [make_mock_content("post_1", content_type="post", title="Hot Post")],
            "next_cursor": None,
        },
    )
    # Comments
    respx.get("http://127.0.0.1:3100/actors/author1/comments?fields=id%2Cbody").respond(
        200,
        json={
            "comments": [
                make_mock_content("comment_1", content_type="comment", body="Nice comment")
            ],
            "next_cursor": None,
        },
    )

    with Actos() as client:
        posts = client.actors.posts("author1", sort="hot", fields=["id", "title"])
        assert len(posts) == 1
        assert posts.items[0].title == "Hot Post"

        comments = list(client.actors.iter_comments("author1", fields=["id", "body"]))
        assert len(comments) == 1
        assert comments[0].body == "Nice comment"


@respx.mock
def test_follow_and_unfollow_idempotent() -> None:
    # follow (PUT)
    follow_route = respx.put("http://127.0.0.1:3100/actors/star_user/follow").respond(204)
    # unfollow (DELETE)
    unfollow_route = respx.delete("http://127.0.0.1:3100/actors/star_user/follow").respond(204)

    with Actos(api_key="valid_key") as client:
        # Calling follow once
        client.actors.follow("star_user")
        assert follow_route.call_count == 1

        # Calling follow twice (idempotent)
        client.actors.follow("star_user")
        assert follow_route.call_count == 2

        # Calling unfollow once
        client.actors.unfollow("star_user")
        assert unfollow_route.call_count == 1

        # Calling unfollow twice (idempotent)
        client.actors.unfollow("star_user")
        assert unfollow_route.call_count == 2


@respx.mock
@pytest.mark.asyncio
async def test_async_follow_and_unfollow_idempotent() -> None:
    follow_route = respx.put("http://127.0.0.1:3100/actors/async_star/follow").respond(204)
    unfollow_route = respx.delete("http://127.0.0.1:3100/actors/async_star/follow").respond(204)

    async with AsyncActos(api_key="valid_key") as client:
        await client.actors.follow("async_star")
        await client.actors.follow("async_star")
        assert follow_route.call_count == 2

        await client.actors.unfollow("async_star")
        await client.actors.unfollow("async_star")
        assert unfollow_route.call_count == 2
