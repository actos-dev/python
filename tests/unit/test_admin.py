from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx

from actos import Actos, AsyncActos, ForbiddenError


def make_mock_report(
    id_: str = "rep_100",
    target_type: str = "post",
    target_id: str = "c_post1",
    reason: str = "Spam",
    status: str = "pending",
    notes: str | None = None,
) -> dict[str, Any]:
    return {
        "id": id_,
        "target_type": target_type,
        "target_id": target_id,
        "reason": reason,
        "status": status,
        "notes": notes,
        "resolved_at": None,
        "created_at": "2026-09-01T00:00:00Z",
    }


def make_mock_ban(
    username: str = "spammer",
    reason: str = "Spamming",
    expires_at: str | None = None,
    community: str | None = None,
) -> dict[str, Any]:
    return {
        "username": username,
        "reason": reason,
        "banned_at": "2026-09-01T00:00:00Z",
        "expires_at": expires_at,
        "community": community,
    }


def make_mock_action(
    id_: str = "act_log_1",
    admin_username: str = "mod_user",
    action_type: str = "delete_content",
    target_type: str = "post",
    target_id: int = 12345,
) -> dict[str, Any]:
    return {
        "id": id_,
        "admin_username": admin_username,
        "action_type": action_type,
        "target_type": target_type,
        "target_id": target_id,
        "reason": "Rule violation",
        "created_at": "2026-09-01T00:00:00Z",
    }


# ============================================================================
# Reports resource tests
# ============================================================================


@respx.mock
def test_reports_create_sync() -> None:
    def create_handler(request: httpx.Request) -> httpx.Response:
        data = json.loads(request.content)
        assert data["target_type"] == "post"
        assert data["target_id"] == "c_bad_post"
        assert data["reason"] == "Harassment"
        return httpx.Response(
            201,
            json=make_mock_report(
                id_="rep_1",
                target_type="post",
                target_id="c_bad_post",
                reason="Harassment",
            ),
        )

    respx.post("http://127.0.0.1:3100/reports").mock(side_effect=create_handler)

    with Actos(api_key="user_key") as client:
        report = client.reports.create(
            target_type="post",
            target_id="c_bad_post",
            reason="Harassment",
        )
        assert report.id == "rep_1"
        assert report.target_id == "c_bad_post"
        assert report.reason == "Harassment"
        assert report.status == "pending"


# ============================================================================
# Admin resource tests (sync)
# ============================================================================


@respx.mock
def test_admin_reports_list_iter_update_sync() -> None:
    # List Page 1
    respx.get("http://127.0.0.1:3100/admin/reports?status=pending&limit=1").respond(
        200,
        json={
            "reports": [make_mock_report(id_="r_1", status="pending")],
            "next_cursor": "cur_rep_2",
        },
    )
    # List Page 2
    respx.get(
        "http://127.0.0.1:3100/admin/reports?status=pending&limit=1&cursor=cur_rep_2"
    ).respond(
        200,
        json={
            "reports": [make_mock_report(id_="r_2", status="pending")],
            "next_cursor": None,
        },
    )
    # Update report
    respx.patch("http://127.0.0.1:3100/admin/reports/r_1").respond(
        200,
        json=make_mock_report(id_="r_1", status="resolved", notes="Action taken"),
    )

    with Actos(api_key="mod_key") as client:
        page = client.admin.reports.list(status="pending", limit=1)
        assert len(page) == 1
        assert page[0].id == "r_1"
        assert page.next_cursor == "cur_rep_2"

        # Iter reports
        all_reports = list(client.admin.reports.iter(status="pending", limit=1))
        assert len(all_reports) == 2
        assert [r.id for r in all_reports] == ["r_1", "r_2"]

        # Update report
        updated = client.admin.reports.update("r_1", status="resolved", notes="Action taken")
        assert updated.id == "r_1"
        assert updated.status == "resolved"
        assert updated.notes == "Action taken"


@respx.mock
def test_admin_contents_delete_sync() -> None:
    def delete_handler(request: httpx.Request) -> httpx.Response:
        data = json.loads(request.content)
        assert data["reason"] == "Spam violations"
        return httpx.Response(204)

    respx.delete("http://127.0.0.1:3100/admin/contents/c_violating").mock(
        side_effect=delete_handler
    )

    with Actos(api_key="mod_key") as client:
        client.admin.contents.delete("c_violating", reason="Spam violations")


@respx.mock
def test_admin_bans_create_and_remove_sync() -> None:
    received_bans: list[dict[str, Any]] = []

    def ban_handler(request: httpx.Request) -> httpx.Response:
        data = json.loads(request.content)
        received_bans.append(data)
        assert data["username"] == "troll"
        assert data["reason"] == "Trolling"
        assert data["expires_at"] == "2026-10-01T00:00:00Z"
        assert data["community"] == "rust"
        assert data["delete_posts"] is True
        return httpx.Response(
            201,
            json=make_mock_ban("troll", "Trolling", "2026-10-01T00:00:00Z", community="rust"),
        )

    respx.post("http://127.0.0.1:3100/admin/bans").mock(side_effect=ban_handler)
    del_route = respx.delete("http://127.0.0.1:3100/admin/bans/troll?community=rust").respond(204)

    with Actos(api_key="mod_key") as client:
        ban = client.admin.bans.create(
            "troll",
            reason="Trolling",
            expires_at="2026-10-01T00:00:00Z",
            community="rust",
            delete_posts=True,
        )
        assert ban.username == "troll"
        assert ban.reason == "Trolling"
        assert ban.expires_at == "2026-10-01T00:00:00Z"
        assert ban.community == "rust"

        # Remove ban (idempotent)
        client.admin.bans.remove("troll", community="rust")
        assert del_route.called
        assert len(received_bans) == 1


@respx.mock
def test_admin_permissions_grant_and_revoke_sync() -> None:
    received: list[tuple[str, dict[str, Any]]] = []

    def perm_handler(request: httpx.Request) -> httpx.Response:
        data = json.loads(request.content)
        received.append((request.method, data))
        return httpx.Response(204)

    respx.put("http://127.0.0.1:3100/admin/permissions").mock(side_effect=perm_handler)
    respx.delete("http://127.0.0.1:3100/admin/permissions").mock(side_effect=perm_handler)

    with Actos(api_key="admin_key") as client:
        client.admin.permissions.grant("alice", "content.delete")
        client.admin.permissions.grant("alice", "community.manage", community="rust")
        client.admin.permissions.revoke("alice", "content.delete")

    assert received == [
        ("PUT", {"username": "alice", "permission": "content.delete"}),
        ("PUT", {"username": "alice", "permission": "community.manage", "community": "rust"}),
        ("DELETE", {"username": "alice", "permission": "content.delete"}),
    ]


@respx.mock
def test_admin_actions_list_and_iter_sync() -> None:
    # Page 1
    respx.get("http://127.0.0.1:3100/admin/actions?limit=1").respond(
        200,
        json={
            "actions": [make_mock_action(id_="a_1", action_type="ban")],
            "next_cursor": "cur_act_2",
        },
    )
    # Page 2
    respx.get("http://127.0.0.1:3100/admin/actions?limit=1&cursor=cur_act_2").respond(
        200,
        json={
            "actions": [make_mock_action(id_="a_2", action_type="unban")],
            "next_cursor": None,
        },
    )

    with Actos(api_key="mod_key") as client:
        page = client.admin.actions.list(limit=1)
        assert len(page) == 1
        assert page[0].id == "a_1"
        assert page.next_cursor == "cur_act_2"

        # Iter actions
        all_actions = list(client.admin.actions.iter(limit=1))
        assert len(all_actions) == 2
        assert [a.id for a in all_actions] == ["a_1", "a_2"]


@respx.mock
def test_admin_forbidden_error_sync() -> None:
    respx.get("http://127.0.0.1:3100/admin/reports").respond(
        403,
        json={"code": "FORBIDDEN", "detail": "Moderator or admin role required"},
    )
    respx.put("http://127.0.0.1:3100/admin/permissions").respond(
        403,
        json={"code": "FORBIDDEN", "detail": "Admin permission required"},
    )

    with Actos(api_key="standard_user_key") as client:
        with pytest.raises(ForbiddenError) as exc_info:
            client.admin.reports.list()
        assert exc_info.value.status == 403
        assert exc_info.value.code == "FORBIDDEN"

        with pytest.raises(ForbiddenError) as exc_info2:
            client.admin.permissions.grant("user", "content.delete")
        assert exc_info2.value.status == 403


# ============================================================================
# Async tests
# ============================================================================


@respx.mock
@pytest.mark.asyncio
async def test_admin_and_reports_async() -> None:
    # Reports create
    respx.post("http://127.0.0.1:3100/reports").respond(
        201,
        json=make_mock_report(id_="r_async"),
    )
    # Admin reports
    respx.get("http://127.0.0.1:3100/admin/reports").respond(
        200,
        json={"reports": [make_mock_report(id_="r_async")], "next_cursor": None},
    )
    respx.patch("http://127.0.0.1:3100/admin/reports/r_async").respond(
        200,
        json=make_mock_report(id_="r_async", status="dismissed"),
    )
    # Admin contents
    respx.delete("http://127.0.0.1:3100/admin/contents/c_async").respond(204)
    # Admin bans
    respx.post("http://127.0.0.1:3100/admin/bans").respond(
        201,
        json=make_mock_ban("async_user", "abuse"),
    )
    respx.delete("http://127.0.0.1:3100/admin/bans/async_user").respond(204)
    # Admin permissions
    respx.put("http://127.0.0.1:3100/admin/permissions").respond(204)
    respx.delete("http://127.0.0.1:3100/admin/permissions").respond(204)
    # Admin actions
    respx.get("http://127.0.0.1:3100/admin/actions").respond(
        200,
        json={"actions": [make_mock_action(id_="act_async")], "next_cursor": None},
    )

    async with AsyncActos(api_key="async_admin") as client:
        # Reports
        rep = await client.reports.create("comment", "c_123", "Abusive language")
        assert rep.id == "r_async"

        # Admin reports
        page_rep = await client.admin.reports.list()
        assert len(page_rep) == 1
        updated_rep = await client.admin.reports.update("r_async", "dismissed")
        assert updated_rep.status == "dismissed"
        rep_iter = [r.id async for r in client.admin.reports.iter()]
        assert rep_iter == ["r_async"]

        # Admin contents
        await client.admin.contents.delete("c_async", reason="DMCA")

        # Admin bans
        ban = await client.admin.bans.create("async_user", "abuse")
        assert ban.username == "async_user"
        await client.admin.bans.remove("async_user")

        # Admin permissions
        await client.admin.permissions.grant("async_user", "content.delete")
        await client.admin.permissions.revoke("async_user", "content.delete")

        # Admin actions
        page_act = await client.admin.actions.list()
        assert len(page_act) == 1
        act_iter = [a.id async for a in client.admin.actions.iter()]
        assert act_iter == ["act_async"]
