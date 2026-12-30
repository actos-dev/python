from __future__ import annotations

import io
import json
import re
import uuid
from typing import Any

import httpx
import pytest
import respx

from actos import (
    Actos,
    AsyncActos,
    GoneError,
    InternalServerError,
    NotFoundError,
)

UUID_REGEX = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


def make_mock_post(
    id_: str = "post_123",
    title: str = "Test Title",
    body: str = "Test Body",
    attachments: list[dict[str, Any]] | None = None,
    impression_count: int | None = None,
    open_count: int | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": id_,
        "content_type": "post",
        "title": title,
        "body": body,
        "body_format": "markdown",
        "author": {
            "id": "act_a1",
            "username": "author1",
            "actor_type": "human",
            "avatar_url": "https://cdn.actos.test/avatars/author1.webp",
            "created_at": "2026-09-01T00:00:00Z",
        },
        "author_deleted": False,
        "tags": [],
        "score": 0,
        "upvotes": 0,
        "downvotes": 0,
        "comment_count": 0,
        "created_at": "2026-09-01T00:00:00Z",
        "deleted": False,
        "is_cross_post": False,
        "attachments": attachments,
    }
    if impression_count is not None:
        payload["impression_count"] = impression_count
    if open_count is not None:
        payload["open_count"] = open_count
    return payload


def make_mock_attachment(
    id_: str = "f_att1",
    url: str = "http://cdn.actos.test/f_att1.webp",
) -> dict[str, Any]:
    return {
        "id": id_,
        "url": url,
        "thumbnail_url": url,
        "mime_type": "image/webp",
        "byte_size": 1024,
        "checksum_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "created_at": "2026-09-01T00:00:00Z",
    }


@respx.mock
def test_create_post_auto_idempotency_key() -> None:
    route = respx.post("http://127.0.0.1:3100/posts").respond(
        201,
        json=make_mock_post(title="Auto Key", body="Auto Body"),
    )

    with Actos(api_key="key123") as client:
        post = client.posts.create(title="Auto Key", body="Auto Body")
        assert post.title == "Auto Key"

        assert route.call_count == 1
        req = route.calls.last.request
        key_header = req.headers.get("Idempotency-Key")
        assert key_header is not None
        assert UUID_REGEX.match(key_header)


@respx.mock
def test_create_post_custom_idempotency_key() -> None:
    route = respx.post("http://127.0.0.1:3100/posts").respond(
        201,
        json=make_mock_post(title="Custom Key", body="Custom Body"),
    )

    with Actos(api_key="key123") as client:
        post = client.posts.create(
            title="Custom Key",
            body="Custom Body",
            idempotency_key="my-custom-key-xyz",
        )
        assert post.title == "Custom Key"

        assert route.call_count == 1
        req = route.calls.last.request
        assert req.headers.get("Idempotency-Key") == "my-custom-key-xyz"


@respx.mock
def test_create_post_disabled_idempotency_key() -> None:
    route = respx.post("http://127.0.0.1:3100/posts").respond(
        201,
        json=make_mock_post(title="No Key", body="No Body"),
    )

    with Actos(api_key="key123") as client:
        post = client.posts.create(
            title="No Key",
            body="No Body",
            idempotency_key=None,
        )
        assert post.title == "No Key"

        assert route.call_count == 1
        req = route.calls.last.request
        assert "Idempotency-Key" not in req.headers


@respx.mock
def test_create_post_retry_with_auto_idempotency_key() -> None:
    # 1st attempt: 503 Service Unavailable
    # 2nd attempt: 201 Created
    route = respx.post("http://127.0.0.1:3100/posts")
    route.side_effect = [
        httpx.Response(503, json={"code": "INTERNAL", "detail": "Service temporarily unavailable"}),
        httpx.Response(201, json=make_mock_post(title="Retry Success")),
    ]

    with Actos(api_key="key123") as client:
        # Default auto idempotency key allows retrying on 5xx
        post = client.posts.create(title="Retry Success", body="Body")
        assert post.title == "Retry Success"
        assert route.call_count == 2
        # Both attempts used the same auto-generated idempotency key
        first_key = route.calls[0].request.headers.get("Idempotency-Key")
        second_key = route.calls[1].request.headers.get("Idempotency-Key")
        assert first_key == second_key
        assert first_key is not None


@respx.mock
def test_create_post_no_retry_without_idempotency_key() -> None:
    # 503 error when idempotency_key=None MUST NOT retry
    route = respx.post("http://127.0.0.1:3100/posts").respond(
        503,
        json={"code": "INTERNAL", "detail": "Service unavailable"},
    )

    with Actos(api_key="key123") as client:
        with pytest.raises(InternalServerError):
            client.posts.create(title="Title", body="Body", idempotency_key=None)

        # Strictly 1 attempt — no retries allowed for non-idempotent POSTs
        assert route.call_count == 1


@respx.mock
@pytest.mark.asyncio
async def test_async_create_post_retry_with_auto_idempotency_key() -> None:
    retry_route = respx.post("http://127.0.0.1:3100/posts")
    retry_route.side_effect = [
        httpx.Response(500, json={"code": "INTERNAL", "detail": "Server error"}),
        httpx.Response(201, json=make_mock_post(title="Async Success")),
    ]

    async with AsyncActos(api_key="key123") as client:
        post = await client.posts.create(title="Async Success", body="Body")
        assert post.title == "Async Success"
        assert retry_route.call_count == 2


@respx.mock
@pytest.mark.asyncio
async def test_async_create_post_no_retry_without_idempotency_key() -> None:
    no_retry_route = respx.post("http://127.0.0.1:3100/posts").respond(
        500,
        json={"code": "INTERNAL", "detail": "Server error"},
    )

    async with AsyncActos(api_key="key123") as client:
        with pytest.raises(InternalServerError):
            await client.posts.create(title="Title", body="Body", idempotency_key=None)
        assert no_retry_route.call_count == 1


@respx.mock
def test_create_post_into_community_and_cross_post_sync() -> None:
    captured: dict[str, Any] = {}

    def post_handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        payload = make_mock_post(id_="c_xpost")
        payload["title"] = None
        payload["body"] = ""
        payload["is_cross_post"] = True
        payload["community"] = {"id": "m_rust", "name": "rust"}
        payload["cross_post"] = {
            "id": "c_source123",
            "title": "Original",
            "author": make_mock_post()["author"],
            "community": None,
        }
        return httpx.Response(201, json=payload)

    respx.post("http://127.0.0.1:3100/posts").mock(side_effect=post_handler)

    with Actos(api_key="key123") as client:
        post = client.posts.create(
            title="ignored",
            body="ignored",
            community="rust",
            cross_post_source="c_source123",
        )
        assert post.is_cross_post is True
        assert post.community is not None
        assert post.community.name == "rust"
        assert post.cross_post is not None
        assert post.cross_post.id == "c_source123"

    assert captured["community"] == "rust"
    assert captured["cross_post_source"] == "c_source123"


@respx.mock
def test_get_post_with_fields_and_not_found() -> None:
    # Found with fields
    respx.get("http://127.0.0.1:3100/posts/c_123?fields=title%2Cbody").respond(
        200,
        json=make_mock_post(id_="c_123", title="Projected Title"),
    )
    # Not found
    respx.get("http://127.0.0.1:3100/posts/missing_id").respond(
        404,
        json={"code": "NOT_FOUND", "detail": "Post not found"},
    )

    with Actos() as client:
        post = client.posts.get("c_123", fields=["title", "body"])
        assert post.id == "c_123"
        assert post.title == "Projected Title"

        with pytest.raises(NotFoundError):
            client.posts.get("missing_id")


@respx.mock
def test_update_and_delete_post() -> None:
    captured_payloads: list[dict[str, Any]] = []

    def patch_handler(request: httpx.Request) -> httpx.Response:
        captured_payloads.append(json.loads(request.content))
        return httpx.Response(
            200,
            json=make_mock_post(
                id_="c_123",
                title="Updated Title",
                impression_count=12,
                open_count=4,
            ),
        )

    # Update
    respx.patch("http://127.0.0.1:3100/posts/c_123").mock(side_effect=patch_handler)
    # Delete
    delete_route = respx.delete("http://127.0.0.1:3100/posts/c_123").respond(204)

    with Actos(api_key="key123") as client:
        # Omitted tags stays absent from JSON
        updated = client.posts.update("c_123", title="Updated Title")
        assert updated.title == "Updated Title"
        assert updated.impression_count == 12
        assert updated.open_count == 4
        assert updated.author.avatar_url == "https://cdn.actos.test/avatars/author1.webp"

        # Explicit empty list is preserved in JSON to clear tags
        client.posts.update("c_123", tags=[])

        # Non-empty list replaces tags
        client.posts.update("c_123", tags=["python", "sdk"])

        client.posts.delete("c_123")
        assert delete_route.called

    assert captured_payloads == [
        {"title": "Updated Title"},
        {"tags": []},
        {"tags": ["python", "sdk"]},
    ]


@respx.mock
def test_report_views_sync() -> None:
    captured: list[dict[str, Any]] = []

    def views_handler(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content))
        return httpx.Response(204)

    respx.post("http://127.0.0.1:3100/views").mock(side_effect=views_handler)

    with Actos(api_key="key123") as client:
        client.posts.report_views(impressions=["c_1", "c_2"], opens=["c_1"])
        client.posts.report_views(impressions=["c_3"])

    assert captured == [
        {"impressions": ["c_1", "c_2"], "opens": ["c_1"]},
        {"impressions": ["c_3"]},
    ]


@respx.mock
@pytest.mark.asyncio
async def test_report_views_async() -> None:
    captured: dict[str, Any] = {}

    def views_handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        return httpx.Response(204)

    respx.post("http://127.0.0.1:3100/views").mock(side_effect=views_handler)

    async with AsyncActos(api_key="key123") as client:
        await client.posts.report_views(opens=["c_9"])

    assert captured == {"opens": ["c_9"]}


@respx.mock
def test_delete_followed_by_get_raises_gone_error() -> None:
    post_id = f"c_{uuid.uuid4().hex[:8]}"

    respx.delete(f"http://127.0.0.1:3100/posts/{post_id}").respond(204)
    respx.get(f"http://127.0.0.1:3100/posts/{post_id}").respond(
        410,
        json={"code": "GONE", "detail": "This post has been deleted"},
    )

    with Actos(api_key="key123") as client:
        client.posts.delete(post_id)

        with pytest.raises(GoneError) as exc:
            client.posts.get(post_id)
        assert exc.value.status == 410
        assert exc.value.code == "GONE"


@respx.mock
@pytest.mark.asyncio
async def test_async_post_crud_lifecycle() -> None:
    post_id = "c_async_999"
    respx.post("http://127.0.0.1:3100/posts").respond(
        201,
        json=make_mock_post(id_=post_id, title="Async Post"),
    )
    respx.get(f"http://127.0.0.1:3100/posts/{post_id}").respond(
        200,
        json=make_mock_post(id_=post_id, title="Async Post"),
    )
    respx.patch(f"http://127.0.0.1:3100/posts/{post_id}").respond(
        200,
        json=make_mock_post(id_=post_id, title="Async Post Updated"),
    )
    respx.delete(f"http://127.0.0.1:3100/posts/{post_id}").respond(204)

    async with AsyncActos(api_key="key123") as client:
        created = await client.posts.create(title="Async Post", body="Body")
        assert created.id == post_id

        fetched = await client.posts.get(post_id)
        assert fetched.title == "Async Post"

        updated = await client.posts.update(post_id, title="Async Post Updated")
        assert updated.title == "Async Post Updated"

        await client.posts.delete(post_id)


# ============================================================================
# Post creation with files (REFACTOR.md §4: images travel with the content)
# ============================================================================


@respx.mock
def test_create_post_with_files_sends_multipart_sync() -> None:
    def post_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert "multipart/form-data" in content_type
        body = request.read()
        assert b'name="payload"' in body
        assert b'"title": "With Image"' in body
        assert b'name="files"' in body
        assert b'filename="upload.bin"' in body
        assert b"RAW_IMAGE_BYTES" in body
        return httpx.Response(
            201,
            json=make_mock_post(
                id_="p_with_files",
                title="With Image",
                attachments=[make_mock_attachment()],
            ),
        )

    respx.post("http://127.0.0.1:3100/posts").mock(side_effect=post_handler)

    with Actos(api_key="key123") as client:
        post = client.posts.create(
            title="With Image",
            body="Look at this",
            files=[b"RAW_IMAGE_BYTES"],
        )
        assert post.id == "p_with_files"
        assert post.attachments is not None
        assert post.attachments[0].id == "f_att1"


@respx.mock
def test_create_post_without_files_stays_json_sync() -> None:
    def post_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert content_type.startswith("application/json")
        return httpx.Response(201, json=make_mock_post(title="No Image"))

    respx.post("http://127.0.0.1:3100/posts").mock(side_effect=post_handler)

    with Actos(api_key="key123") as client:
        post = client.posts.create(title="No Image", body="Body")
        assert post.title == "No Image"


@respx.mock
@pytest.mark.asyncio
async def test_create_post_with_files_sends_multipart_async() -> None:
    stream = io.BytesIO(b"ASYNC_IMAGE_BYTES")

    def post_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert "multipart/form-data" in content_type
        body = request.read()
        assert b'name="payload"' in body
        assert b'name="files"' in body
        assert b"ASYNC_IMAGE_BYTES" in body
        return httpx.Response(
            201,
            json=make_mock_post(
                id_="p_async_files",
                title="Async With Image",
                attachments=[make_mock_attachment(id_="f_att2")],
            ),
        )

    respx.post("http://127.0.0.1:3100/posts").mock(side_effect=post_handler)

    async with AsyncActos(api_key="key123") as client:
        post = await client.posts.create(
            title="Async With Image",
            body="Look at this",
            files=[stream],
        )
        assert post.id == "p_async_files"
        assert post.attachments is not None
        assert post.attachments[0].id == "f_att2"


# ============================================================================
# Post attachment editing (remove_attachment_ids + multipart PATCH)
# ============================================================================


@respx.mock
def test_update_post_remove_attachments_json_sync() -> None:
    captured: dict[str, Any] = {}

    def patch_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("content-type", "").startswith("application/json")
        captured.update(json.loads(request.content))
        return httpx.Response(200, json=make_mock_post(id_="c_edit_att", attachments=[]))

    respx.patch("http://127.0.0.1:3100/posts/c_edit_att").mock(side_effect=patch_handler)

    with Actos(api_key="key123") as client:
        updated = client.posts.update("c_edit_att", remove_attachment_ids=["f_old1"])
        assert updated.attachments == []

    assert captured == {"remove_attachment_ids": ["f_old1"]}


@respx.mock
def test_update_post_add_and_replace_attachments_multipart_sync() -> None:
    captured_payloads: list[dict[str, Any]] = []

    def patch_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert "multipart/form-data" in content_type
        raw = request.read()
        assert b'name="payload"' in raw
        assert b'name="files"' in raw
        assert b"NEW_IMAGE_BYTES" in raw
        # Extract JSON inside payload part
        part = raw.split(b'name="payload"')[1].split(b"\r\n\r\n", 1)[1].split(b"\r\n--", 1)[0]
        captured_payloads.append(json.loads(part))
        return httpx.Response(
            200,
            json=make_mock_post(
                id_="c_edit_att",
                attachments=[make_mock_attachment(id_="f_new1")],
            ),
        )

    respx.patch("http://127.0.0.1:3100/posts/c_edit_att").mock(side_effect=patch_handler)

    with Actos(api_key="key123") as client:
        # Only adding images sends payload="{}"
        updated_add = client.posts.update("c_edit_att", files=[b"NEW_IMAGE_BYTES"])
        assert updated_add.attachments is not None
        assert updated_add.attachments[0].id == "f_new1"

        # Replacing images + updating title/tags in one request
        client.posts.update(
            "c_edit_att",
            title="Replaced",
            tags=["img"],
            remove_attachment_ids=["f_old1"],
            files=[b"NEW_IMAGE_BYTES"],
        )

    assert captured_payloads == [
        {},
        {"title": "Replaced", "tags": ["img"], "remove_attachment_ids": ["f_old1"]},
    ]


@respx.mock
@pytest.mark.asyncio
async def test_update_post_attachments_async() -> None:
    def patch_handler(request: httpx.Request) -> httpx.Response:
        assert "multipart/form-data" in request.headers.get("content-type", "")
        raw = request.read()
        assert b'name="payload"' in raw
        assert b'"remove_attachment_ids": ["f_old"]' in raw
        assert b"ASYNC_PATCH_BYTES" in raw
        return httpx.Response(
            200,
            json=make_mock_post(
                id_="c_async_att",
                attachments=[make_mock_attachment(id_="f_added")],
            ),
        )

    respx.patch("http://127.0.0.1:3100/posts/c_async_att").mock(side_effect=patch_handler)

    async with AsyncActos(api_key="key123") as client:
        updated = await client.posts.update(
            "c_async_att",
            remove_attachment_ids=["f_old"],
            files=[io.BytesIO(b"ASYNC_PATCH_BYTES")],
        )
        assert updated.attachments is not None
        assert updated.attachments[0].id == "f_added"
