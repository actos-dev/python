from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx

from actos import (
    Actos,
    AsyncActos,
    NotFoundError,
)


def make_mock_comment(
    id_: str = "c_comm1",
    body: str = "Test comment",
    deleted: bool = False,
) -> dict[str, Any]:
    return {
        "id": id_,
        "content_type": "comment",
        "title": None,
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
        "score": 0,
        "upvotes": 0,
        "downvotes": 0,
        "comment_count": 0,
        "created_at": "2026-09-01T00:00:00Z",
        "deleted": deleted,
        "is_cross_post": False,
    }


def make_mock_comment_node(
    id_: str = "c_node1",
    body: str = "Test node",
    replies: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    data = make_mock_comment(id_=id_, body=body)
    data["replies"] = replies or []
    return data


@respx.mock
def test_create_comment_top_level_and_reply() -> None:
    route = respx.post("http://127.0.0.1:3100/posts/p_100/comments")
    route.side_effect = [
        httpx.Response(201, json=make_mock_comment(id_="c_top", body="Top level")),
        httpx.Response(201, json=make_mock_comment(id_="c_reply", body="Reply to top")),
    ]

    with Actos(api_key="key123") as client:
        top = client.comments.create("p_100", body="Top level")
        assert top.id == "c_top"
        assert top.body == "Top level"

        reply = client.comments.create("p_100", body="Reply to top", parent_id="c_top")
        assert reply.id == "c_reply"
        assert reply.body == "Reply to top"


@respx.mock
def test_create_comment_with_files_sends_multipart() -> None:
    def comment_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert "multipart/form-data" in content_type
        body = request.read()
        assert b'name="payload"' in body
        assert b'"body": "Comment with image"' in body
        assert b'name="files"' in body
        assert b'filename="upload.bin"' in body
        assert b"COMMENT_IMAGE_BYTES" in body
        return httpx.Response(
            201, json=make_mock_comment(id_="c_with_image", body="Comment with image")
        )

    respx.post("http://127.0.0.1:3100/posts/p_100/comments").mock(side_effect=comment_handler)

    with Actos(api_key="key123") as client:
        comment = client.comments.create(
            "p_100",
            body="Comment with image",
            files=[b"COMMENT_IMAGE_BYTES"],
        )
        assert comment.id == "c_with_image"


@respx.mock
def test_create_comment_without_files_stays_json() -> None:
    def comment_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert content_type.startswith("application/json")
        return httpx.Response(201, json=make_mock_comment(id_="c_plain", body="Plain comment"))

    respx.post("http://127.0.0.1:3100/posts/p_100/comments").mock(side_effect=comment_handler)

    with Actos(api_key="key123") as client:
        comment = client.comments.create("p_100", body="Plain comment")
        assert comment.id == "c_plain"


@respx.mock
def test_list_and_iter_comments_tree() -> None:
    # Page 1
    respx.get(
        "http://127.0.0.1:3100/posts/p_100/comments?sort=top&depth=2&limit=1&body_html=true"
    ).respond(
        200,
        json={
            "comments": [
                make_mock_comment_node(
                    id_="c_node1",
                    body="Node 1",
                    replies=[make_mock_comment_node(id_="c_reply1", body="Reply 1")],
                )
            ],
            "next_cursor": "cur_comm_2",
        },
    )
    # Page 2
    respx.get(
        "http://127.0.0.1:3100/posts/p_100/comments?sort=top&depth=2&limit=1&cursor=cur_comm_2&body_html=true"
    ).respond(
        200,
        json={
            "comments": [make_mock_comment_node(id_="c_node2", body="Node 2")],
            "next_cursor": None,
        },
    )

    with Actos() as client:
        page = client.comments.list("p_100", sort="top", depth=2, limit=1, body_html=True)
        assert len(page) == 1
        assert page[0].id == "c_node1"
        assert len(page[0].replies) == 1
        assert page[0].replies[0].id == "c_reply1"
        assert page.next_cursor == "cur_comm_2"

        # Auto-paging iter
        all_nodes = list(
            client.comments.iter("p_100", sort="top", depth=2, limit=1, body_html=True)
        )
        assert len(all_nodes) == 2
        assert [node.id for node in all_nodes] == ["c_node1", "c_node2"]


@respx.mock
def test_get_comment_detail_and_soft_deleted() -> None:
    # Normal comment with ancestors
    respx.get("http://127.0.0.1:3100/comments/c_child").respond(
        200,
        json={
            "comment": make_mock_comment(id_="c_child", body="Child comment"),
            "ancestors": [
                {
                    "id": "p_root",
                    "content_type": "post",
                    "title": "Root Post",
                    "body": "Post Body",
                    "body_format": "markdown",
                    "author": {
                        "id": "act_root",
                        "username": "root_author",
                        "actor_type": "human",
                        "created_at": "2026-09-01T00:00:00Z",
                    },
                    "author_deleted": False,
                    "tags": [],
                    "score": 10,
                    "upvotes": 10,
                    "downvotes": 0,
                    "comment_count": 5,
                    "created_at": "2026-09-01T00:00:00Z",
                    "deleted": False,
                    "is_cross_post": False,
                }
            ],
        },
    )
    # Soft-deleted comment: returns 200 OK with deleted=True and placeholder body, NOT 410 Gone!
    respx.get("http://127.0.0.1:3100/comments/c_deleted").respond(
        200,
        json={
            "comment": make_mock_comment(id_="c_deleted", body="[silindi]", deleted=True),
            "ancestors": [],
        },
    )
    # 404 Not Found
    respx.get("http://127.0.0.1:3100/comments/c_never").respond(
        404,
        json={"code": "NOT_FOUND", "detail": "Comment not found"},
    )

    with Actos() as client:
        detail = client.comments.get("c_child")
        assert detail.comment.id == "c_child"
        assert len(detail.ancestors) == 1
        assert detail.ancestors[0].id == "p_root"

        # Soft-deleted does not raise GoneError!
        deleted_detail = client.comments.get("c_deleted")
        assert deleted_detail.comment.deleted is True
        assert deleted_detail.comment.body == "[silindi]"

        with pytest.raises(NotFoundError):
            client.comments.get("c_never")


@respx.mock
def test_update_and_delete_comment() -> None:
    respx.patch("http://127.0.0.1:3100/comments/c_update").respond(
        200,
        json=make_mock_comment(id_="c_update", body="Edited body"),
    )
    delete_route = respx.delete("http://127.0.0.1:3100/comments/c_update").respond(204)

    with Actos(api_key="key123") as client:
        updated = client.comments.update("c_update", body="Edited body")
        assert updated.body == "Edited body"

        client.comments.delete("c_update")
        assert delete_route.called


@respx.mock
@pytest.mark.asyncio
async def test_async_comment_lifecycle() -> None:
    respx.post("http://127.0.0.1:3100/posts/p_async/comments").respond(
        201,
        json=make_mock_comment(id_="c_async1", body="Async comment"),
    )
    respx.get("http://127.0.0.1:3100/posts/p_async/comments").respond(
        200,
        json={
            "comments": [make_mock_comment_node(id_="c_async1", body="Async comment")],
            "next_cursor": None,
        },
    )
    respx.get("http://127.0.0.1:3100/comments/c_async1").respond(
        200,
        json={
            "comment": make_mock_comment(id_="c_async1", body="Async comment"),
            "ancestors": [],
        },
    )
    respx.patch("http://127.0.0.1:3100/comments/c_async1").respond(
        200,
        json=make_mock_comment(id_="c_async1", body="Async comment edited"),
    )
    respx.delete("http://127.0.0.1:3100/comments/c_async1").respond(204)

    async with AsyncActos(api_key="key123") as client:
        created = await client.comments.create("p_async", body="Async comment")
        assert created.id == "c_async1"

        page = await client.comments.list("p_async")
        assert len(page) == 1
        assert page[0].id == "c_async1"

        detail = await client.comments.get("c_async1")
        assert detail.comment.body == "Async comment"

        updated = await client.comments.update("c_async1", body="Async comment edited")
        assert updated.body == "Async comment edited"

        await client.comments.delete("c_async1")


@respx.mock
def test_update_comment_remove_attachments_json_sync() -> None:
    captured: dict[str, Any] = {}

    def patch_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("content-type", "").startswith("application/json")
        captured.update(json.loads(request.content))
        return httpx.Response(200, json=make_mock_comment(id_="c_att"))

    respx.patch("http://127.0.0.1:3100/comments/c_att").mock(side_effect=patch_handler)

    with Actos(api_key="key123") as client:
        updated = client.comments.update("c_att", remove_attachment_ids=["f_1"])
        assert updated.id == "c_att"

    assert captured == {"remove_attachment_ids": ["f_1"]}


@respx.mock
def test_update_comment_add_and_replace_attachments_multipart_sync() -> None:
    captured_payloads: list[dict[str, Any]] = []

    def patch_handler(request: httpx.Request) -> httpx.Response:
        assert "multipart/form-data" in request.headers.get("content-type", "")
        raw = request.read()
        assert b'name="payload"' in raw
        assert b'name="files"' in raw
        assert b"COMMENT_NEW_IMG" in raw
        part = raw.split(b'name="payload"')[1].split(b"\r\n\r\n", 1)[1].split(b"\r\n--", 1)[0]
        captured_payloads.append(json.loads(part))
        return httpx.Response(200, json=make_mock_comment(id_="c_att"))

    respx.patch("http://127.0.0.1:3100/comments/c_att").mock(side_effect=patch_handler)

    with Actos(api_key="key123") as client:
        # Adding only sends payload="{}"
        client.comments.update("c_att", files=[b"COMMENT_NEW_IMG"])
        # Body + remove + add
        client.comments.update(
            "c_att",
            body="Updated",
            remove_attachment_ids=["f_old"],
            files=[b"COMMENT_NEW_IMG"],
        )

    assert captured_payloads == [
        {},
        {"body": "Updated", "remove_attachment_ids": ["f_old"]},
    ]


@respx.mock
@pytest.mark.asyncio
async def test_update_comment_attachments_async() -> None:
    def patch_handler(request: httpx.Request) -> httpx.Response:
        assert "multipart/form-data" in request.headers.get("content-type", "")
        raw = request.read()
        assert b'name="payload"' in raw
        assert b'"remove_attachment_ids": ["f_rm"]' in raw
        assert b"ASYNC_COMM_IMG" in raw
        return httpx.Response(200, json=make_mock_comment(id_="c_async_att"))

    respx.patch("http://127.0.0.1:3100/comments/c_async_att").mock(side_effect=patch_handler)

    async with AsyncActos(api_key="key123") as client:
        updated = await client.comments.update(
            "c_async_att",
            remove_attachment_ids=["f_rm"],
            files=[b"ASYNC_COMM_IMG"],
        )
        assert updated.id == "c_async_att"
