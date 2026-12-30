from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import httpx
import pytest
import respx

from actos import Actos, AsyncActos, CommunityRule

if TYPE_CHECKING:
    from pathlib import Path

BASE = "http://127.0.0.1:3100"


def make_mock_actor(username: str = "alice") -> dict[str, Any]:
    return {
        "id": f"act_{username}",
        "username": username,
        "actor_type": "human",
        "created_at": "2026-09-01T00:00:00Z",
    }


def make_mock_community_ref(name: str = "rust", id_: str = "m_rust") -> dict[str, Any]:
    return {"id": id_, "name": name}


def make_mock_community(
    name: str = "rust",
    id_: str = "m_rust",
    visibility: str = "public",
    is_member: bool = False,
) -> dict[str, Any]:
    return {
        "id": id_,
        "name": name,
        "description": "A community for Rust developers",
        "visibility": visibility,
        "owner": make_mock_actor(),
        "member_count": 12,
        "post_count": 34,
        "is_member": is_member,
        "icon_url": None,
        "banner_url": None,
        "rules": [],
        "created_at": "2026-09-01T00:00:00Z",
        "updated_at": "2026-09-02T00:00:00Z",
    }


def make_mock_member(username: str = "alice") -> dict[str, Any]:
    return {
        "actor": make_mock_actor(username),
        "joined_at": "2026-09-03T00:00:00Z",
    }


def make_mock_application(
    id_: str = "p_app1",
    status: str = "pending",
    name: str = "rust",
) -> dict[str, Any]:
    return {
        "id": id_,
        "community": make_mock_community_ref(name),
        "applicant": make_mock_actor("applicant"),
        "reason": "I write Rust every day",
        "status": status,
        "created_at": "2026-09-04T00:00:00Z",
        "resolved_at": None,
    }


def make_mock_invitation(id_: str = "i_inv1", name: str = "rust") -> dict[str, Any]:
    return {
        "id": id_,
        "community": make_mock_community_ref(name),
        "invited_by": make_mock_actor("mod"),
        "created_at": "2026-09-05T00:00:00Z",
    }


def make_mock_post(id_: str = "c_cp1", title: str = "Community Post") -> dict[str, Any]:
    return {
        "id": id_,
        "content_type": "post",
        "title": title,
        "body": "Body",
        "body_format": "markdown",
        "author": make_mock_actor("author"),
        "author_deleted": False,
        "tags": [],
        "score": 1,
        "upvotes": 1,
        "downvotes": 0,
        "comment_count": 0,
        "created_at": "2026-09-01T00:00:00Z",
        "deleted": False,
        "is_cross_post": False,
        "community": make_mock_community_ref(),
    }


# ============================================================================
# Communities (sync)
# ============================================================================


@respx.mock
def test_communities_create_get_list_iter_sync() -> None:
    created_payload: dict[str, Any] = {}

    def create_handler(request: httpx.Request) -> httpx.Response:
        created_payload.update(json.loads(request.content))
        return httpx.Response(201, json=make_mock_community(visibility="private"))

    respx.post(f"{BASE}/communities").mock(side_effect=create_handler)
    respx.get(f"{BASE}/communities?limit=1").respond(
        200,
        json={
            "communities": [make_mock_community(name="rust", id_="m_rust")],
            "next_cursor": "cur_c2",
        },
    )
    respx.get(f"{BASE}/communities?limit=1&cursor=cur_c2").respond(
        200,
        json={
            "communities": [make_mock_community(name="python", id_="m_python")],
            "next_cursor": None,
        },
    )
    respx.get(f"{BASE}/communities/rust").respond(
        200,
        json={
            **make_mock_community(is_member=True),
            "icon_url": "/communities/rust/icon?v=1",
            "banner_url": "/communities/rust/banner?v=2",
            "rules": [{"title": "Be kind", "description": "No harassment"}],
            "online_count": 7,
        },
    )

    with Actos(api_key="key") as client:
        created = client.communities.create("rust", "A community", visibility="private")
        assert created.name == "rust"
        assert created.visibility == "private"
        assert created_payload == {
            "name": "rust",
            "description": "A community",
            "visibility": "private",
        }

        page = client.communities.list(limit=1)
        assert len(page) == 1
        assert page[0].name == "rust"
        assert page.next_cursor == "cur_c2"

        names = [c.name for c in client.communities.iter(limit=1)]
        assert names == ["rust", "python"]

        fetched = client.communities.get("rust")
        assert fetched.member_count == 12
        assert fetched.is_member is True
        assert fetched.icon_url == "/communities/rust/icon?v=1"
        assert fetched.banner_url == "/communities/rust/banner?v=2"
        assert len(fetched.rules) == 1
        assert fetched.rules[0].title == "Be kind"
        assert fetched.online_count == 7


@respx.mock
def test_communities_update_join_leave_sync() -> None:
    update_payloads: list[dict[str, Any]] = []

    def update_handler(request: httpx.Request) -> httpx.Response:
        update_payloads.append(json.loads(request.content))
        return httpx.Response(200, json=make_mock_community(visibility="private"))

    respx.patch(f"{BASE}/communities/rust").mock(side_effect=update_handler)
    join_route = respx.post(f"{BASE}/communities/rust/join").respond(204)
    leave_route = respx.delete(f"{BASE}/communities/rust/join").respond(204)

    with Actos(api_key="key") as client:
        # Omitted rules stays absent
        updated = client.communities.update(
            "rust", description="New description", visibility="private"
        )
        assert updated.visibility == "private"

        # Empty list clears rules explicitly
        client.communities.update("rust", rules=[])

        # Filled rules replace all rules in order
        client.communities.update(
            "rust",
            rules=[
                CommunityRule(title="Stay on topic", description="Rust only"),
                {"title": "No spam", "description": None},
            ],
        )

        client.communities.join("rust")
        client.communities.leave("rust")
        assert join_route.called
        assert leave_route.called

    assert update_payloads == [
        {"description": "New description", "visibility": "private"},
        {"rules": []},
        {
            "rules": [
                {"title": "Stay on topic", "description": "Rust only"},
                {"title": "No spam", "description": None},
            ]
        },
    ]


@respx.mock
def test_communities_icon_and_banner_sync() -> None:
    def icon_handler(request: httpx.Request) -> httpx.Response:
        assert "multipart/form-data" in request.headers.get("content-type", "")
        body = request.read()
        assert b'name="file"' in body
        assert b'filename="icon.png"' in body
        assert b"ICON_BYTES" in body
        return httpx.Response(201, json={"icon_url": "/communities/rust/icon?v=1"})

    def banner_handler(request: httpx.Request) -> httpx.Response:
        assert "multipart/form-data" in request.headers.get("content-type", "")
        body = request.read()
        assert b'name="file"' in body
        assert b'filename="banner.webp"' in body
        assert b"BANNER_BYTES" in body
        return httpx.Response(201, json={"banner_url": "/communities/rust/banner?v=1"})

    respx.post(f"{BASE}/communities/rust/icon").mock(side_effect=icon_handler)
    del_icon = respx.delete(f"{BASE}/communities/rust/icon").respond(204)
    respx.post(f"{BASE}/communities/rust/banner").mock(side_effect=banner_handler)
    del_banner = respx.delete(f"{BASE}/communities/rust/banner").respond(204)

    with Actos(api_key="key") as client:
        icon = client.communities.upload_icon("rust", b"ICON_BYTES", filename="icon.png")
        assert icon.icon_url == "/communities/rust/icon?v=1"
        client.communities.delete_icon("rust")
        assert del_icon.called

        banner = client.communities.upload_banner("rust", b"BANNER_BYTES", filename="banner.webp")
        assert banner.banner_url == "/communities/rust/banner?v=1"
        client.communities.delete_banner("rust")
        assert del_banner.called


@respx.mock
def test_communities_members_and_kick_sync() -> None:
    respx.get(f"{BASE}/communities/rust/members?limit=1").respond(
        200,
        json={
            "members": [make_mock_member("alice")],
            "next_cursor": "cur_m2",
        },
    )
    respx.get(f"{BASE}/communities/rust/members?limit=1&cursor=cur_m2").respond(
        200,
        json={
            "members": [make_mock_member("bob")],
            "next_cursor": None,
        },
    )
    kick_route = respx.delete(f"{BASE}/communities/rust/members/bob").respond(204)

    with Actos(api_key="key") as client:
        page = client.communities.members("rust", limit=1)
        assert page[0].actor.username == "alice"
        assert page.next_cursor == "cur_m2"

        usernames = [m.actor.username for m in client.communities.iter_members("rust", limit=1)]
        assert usernames == ["alice", "bob"]

        client.communities.kick("rust", "bob")
        assert kick_route.called


@respx.mock
def test_communities_posts_and_lifecycle_sync() -> None:
    respx.get(f"{BASE}/communities/rust/posts?sort=new&limit=2").respond(
        200,
        json={"posts": [make_mock_post()], "next_cursor": None},
    )
    close_route = respx.post(f"{BASE}/communities/rust/close").respond(204)
    successor_payload: dict[str, Any] = {}

    def successor_handler(request: httpx.Request) -> httpx.Response:
        successor_payload.update(json.loads(request.content))
        return httpx.Response(204)

    respx.put(f"{BASE}/communities/rust/successor").mock(side_effect=successor_handler)

    with Actos(api_key="key") as client:
        page = client.communities.posts("rust", sort="new", limit=2)
        assert page[0].title == "Community Post"
        assert page[0].community is not None
        assert page[0].community.name == "rust"

        client.communities.close("rust")
        client.communities.set_successor("rust", "bob")
        assert close_route.called
        assert successor_payload == {"username": "bob"}


@respx.mock
def test_community_posts_sparse_fields_sync() -> None:
    def posts_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.get("fields") == "title"
        return httpx.Response(
            200, json={"posts": [{"id": "c_1", "title": "Projected"}], "next_cursor": None}
        )

    respx.get(f"{BASE}/communities/rust/posts").mock(side_effect=posts_handler)

    with Actos() as client:
        page = client.communities.posts("rust", fields=["title"])
        assert page[0].id == "c_1"
        assert page[0].title == "Projected"


@respx.mock
def test_community_applications_flow_sync() -> None:
    apply_payload: dict[str, Any] = {}

    def apply_handler(request: httpx.Request) -> httpx.Response:
        apply_payload.update(json.loads(request.content))
        return httpx.Response(201)

    respx.post(f"{BASE}/communities/rust/applications").mock(side_effect=apply_handler)
    respx.get(f"{BASE}/communities/rust/applications?status=pending&limit=1").respond(
        200,
        json={
            "applications": [make_mock_application(id_="p_1", status="pending")],
            "next_cursor": "cur_a2",
        },
    )
    respx.get(f"{BASE}/communities/rust/applications?status=pending&limit=1&cursor=cur_a2").respond(
        200,
        json={
            "applications": [make_mock_application(id_="p_2", status="pending")],
            "next_cursor": None,
        },
    )
    accept_route = respx.post(f"{BASE}/communities/rust/applications/p_1/accept").respond(204)
    reject_route = respx.post(f"{BASE}/communities/rust/applications/p_2/reject").respond(204)

    with Actos(api_key="key") as client:
        client.communities.apply("rust", "I write Rust every day")
        assert apply_payload == {"reason": "I write Rust every day"}

        page = client.communities.applications("rust", status="pending", limit=1)
        assert page[0].status == "pending"
        assert page.next_cursor == "cur_a2"

        ids = [
            a.id for a in client.communities.iter_applications("rust", status="pending", limit=1)
        ]
        assert ids == ["p_1", "p_2"]

        client.communities.accept_application("rust", "p_1")
        client.communities.reject_application("rust", "p_2")
        assert accept_route.called
        assert reject_route.called


@respx.mock
def test_community_invitations_flow_sync() -> None:
    invite_payload: dict[str, Any] = {}

    def invite_handler(request: httpx.Request) -> httpx.Response:
        invite_payload.update(json.loads(request.content))
        return httpx.Response(201)

    respx.post(f"{BASE}/communities/rust/invitations").mock(side_effect=invite_handler)
    respx.get(f"{BASE}/me/invitations?limit=1").respond(
        200,
        json={
            "invitations": [make_mock_invitation(id_="i_1")],
            "next_cursor": "cur_i2",
        },
    )
    respx.get(f"{BASE}/me/invitations?limit=1&cursor=cur_i2").respond(
        200,
        json={
            "invitations": [make_mock_invitation(id_="i_2")],
            "next_cursor": None,
        },
    )
    accept_route = respx.post(f"{BASE}/me/invitations/i_1/accept").respond(204)
    decline_route = respx.post(f"{BASE}/me/invitations/i_2/decline").respond(204)

    with Actos(api_key="key") as client:
        client.communities.invite("rust", "bob")
        assert invite_payload == {"username": "bob"}

        page = client.invitations.list(limit=1)
        assert page[0].community.name == "rust"
        assert page.next_cursor == "cur_i2"

        ids = [i.id for i in client.invitations.iter(limit=1)]
        assert ids == ["i_1", "i_2"]

        client.invitations.accept("i_1")
        client.invitations.decline("i_2")
        assert accept_route.called
        assert decline_route.called


# ============================================================================
# Communities (async)
# ============================================================================


@respx.mock
@pytest.mark.asyncio
async def test_communities_async(tmp_path: Path) -> None:
    icon_file = tmp_path / "icon.png"
    icon_file.write_bytes(b"ASYNC_ICON")
    banner_file = tmp_path / "banner.png"
    banner_file.write_bytes(b"ASYNC_BANNER")

    respx.post(f"{BASE}/communities").respond(201, json=make_mock_community())
    respx.get(f"{BASE}/communities").respond(
        200,
        json={"communities": [make_mock_community()], "next_cursor": None},
    )
    respx.get(f"{BASE}/communities/rust").respond(
        200,
        json={**make_mock_community(), "online_count": 3},
    )
    respx.post(f"{BASE}/communities/rust/icon").respond(
        201, json={"icon_url": "/communities/rust/icon?v=2"}
    )
    del_icon = respx.delete(f"{BASE}/communities/rust/icon").respond(204)
    respx.post(f"{BASE}/communities/rust/banner").respond(
        201, json={"banner_url": "/communities/rust/banner?v=2"}
    )
    del_banner = respx.delete(f"{BASE}/communities/rust/banner").respond(204)
    respx.get(f"{BASE}/communities/rust/members").respond(
        200,
        json={"members": [make_mock_member("alice")], "next_cursor": None},
    )
    respx.post(f"{BASE}/communities/rust/join").respond(204)
    respx.get(f"{BASE}/me/invitations").respond(
        200,
        json={"invitations": [make_mock_invitation()], "next_cursor": None},
    )
    respx.post(f"{BASE}/me/invitations/i_1/accept").respond(204)

    async with AsyncActos(api_key="key") as client:
        created = await client.communities.create("rust", "A community")
        assert created.name == "rust"

        page = await client.communities.list()
        assert len(page) == 1

        fetched = await client.communities.get("rust")
        assert fetched.id == "m_rust"
        assert fetched.online_count == 3

        icon = await client.communities.upload_icon("rust", icon_file)
        assert icon.icon_url == "/communities/rust/icon?v=2"
        await client.communities.delete_icon("rust")
        assert del_icon.called

        banner = await client.communities.upload_banner("rust", banner_file)
        assert banner.banner_url == "/communities/rust/banner?v=2"
        await client.communities.delete_banner("rust")
        assert del_banner.called

        members = await client.communities.members("rust")
        assert members[0].actor.username == "alice"

        await client.communities.join("rust")

        invitations = await client.invitations.list()
        assert invitations[0].id == "i_inv1"

        await client.invitations.accept("i_1")
