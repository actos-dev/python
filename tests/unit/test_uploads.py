from __future__ import annotations

import io
from typing import TYPE_CHECKING, Any

import httpx
import pytest
import respx

from actos import Actos, AsyncActos, UnsupportedMediaError

if TYPE_CHECKING:
    from pathlib import Path


def make_mock_upload(
    id_: str = "u_100",
    url: str = "http://cdn.actos.test/u_100.png",
    mime_type: str = "image/png",
    byte_size: int = 1024,
) -> dict[str, Any]:
    return {
        "id": id_,
        "url": url,
        "thumbnail_url": url,
        "mime_type": mime_type,
        "byte_size": byte_size,
        "width": 800,
        "height": 600,
        "checksum_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "created_at": "2026-09-01T00:00:00Z",
    }


def make_mock_post(
    id_: str = "p_100",
    title: str = "Attached Post",
    attachments: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "id": id_,
        "content_type": "post",
        "title": title,
        "body": "Post body with attachment",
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
        "tags": [],
        "score": 0,
        "upvotes": 0,
        "downvotes": 0,
        "comment_count": 0,
        "created_at": "2026-09-01T00:00:00Z",
        "deleted": False,
        "attachments": attachments or [],
    }


# ============================================================================
# Sync tests
# ============================================================================


@respx.mock
def test_upload_create_bytes_sync() -> None:
    def upload_handler(request: httpx.Request) -> httpx.Response:
        content_type = request.headers.get("content-type", "")
        assert "multipart/form-data" in content_type
        # Verify content contains filename and bytes
        body = request.read()
        assert b'filename="test.png"' in body
        assert b"RAW_IMAGE_BYTES" in body
        return httpx.Response(201, json=make_mock_upload(id_="u_bytes", mime_type="image/png"))

    respx.post("http://127.0.0.1:3100/uploads").mock(side_effect=upload_handler)

    with Actos(api_key="sec_upload_key") as client:
        upload = client.uploads.create(
            b"RAW_IMAGE_BYTES",
            filename="test.png",
            content_type="image/png",
        )
        assert upload.id == "u_bytes"
        assert upload.mime_type == "image/png"
        assert upload.width == 800
        assert upload.height == 600


@respx.mock
def test_upload_create_filepath_sync(tmp_path: Path) -> None:
    img_file = tmp_path / "diagram.jpg"
    img_file.write_bytes(b"JPEG_MAGIC_BYTES")

    def upload_handler(request: httpx.Request) -> httpx.Response:
        body = request.read()
        assert b'filename="diagram.jpg"' in body
        assert b"JPEG_MAGIC_BYTES" in body
        return httpx.Response(201, json=make_mock_upload(id_="u_path", mime_type="image/jpeg"))

    respx.post("http://127.0.0.1:3100/uploads").mock(side_effect=upload_handler)

    with Actos(api_key="sec_upload_key") as client:
        # Pass Path object
        upload1 = client.uploads.create(img_file)
        assert upload1.id == "u_path"

        # Pass string path
        upload2 = client.uploads.create(str(img_file))
        assert upload2.id == "u_path"


@respx.mock
def test_upload_create_stream_sync() -> None:
    stream = io.BytesIO(b"STREAM_CONTENT")

    def upload_handler(request: httpx.Request) -> httpx.Response:
        body = request.read()
        assert b'filename="custom.bin"' in body
        assert b"STREAM_CONTENT" in body
        return httpx.Response(201, json=make_mock_upload(id_="u_stream"))

    respx.post("http://127.0.0.1:3100/uploads").mock(side_effect=upload_handler)

    with Actos(api_key="sec_upload_key") as client:
        upload = client.uploads.create(stream, filename="custom.bin")
        assert upload.id == "u_stream"


@respx.mock
def test_upload_delete_sync() -> None:
    del_route = respx.delete("http://127.0.0.1:3100/uploads/u_del_123").respond(204)

    with Actos(api_key="sec_upload_key") as client:
        client.uploads.delete("u_del_123")
        assert del_route.called


@respx.mock
def test_upload_unsupported_media_error_sync() -> None:
    respx.post("http://127.0.0.1:3100/uploads").respond(
        415,
        json={"code": "UNSUPPORTED_MEDIA", "detail": "File type not supported or file too large"},
    )

    with Actos(api_key="sec_upload_key") as client:
        with pytest.raises(UnsupportedMediaError) as exc_info:
            client.uploads.create(b"INVALID_DATA")
        assert exc_info.value.status == 415
        assert exc_info.value.code == "UNSUPPORTED_MEDIA"


@respx.mock
def test_upload_and_attach_to_post_sync() -> None:
    # 1. Upload
    respx.post("http://127.0.0.1:3100/uploads").respond(
        201,
        json=make_mock_upload(id_="u_attach_1"),
    )
    # 2. Create post with attachment
    post_route = respx.post("http://127.0.0.1:3100/posts").respond(
        201,
        json=make_mock_post(
            id_="p_with_attach",
            title="Post with attachment",
            attachments=[make_mock_upload(id_="u_attach_1")],
        ),
    )

    with Actos(api_key="sec_upload_key") as client:
        upload = client.uploads.create(b"PICTURE_DATA", filename="shot.png")
        assert upload.id == "u_attach_1"

        post = client.posts.create(
            title="Post with attachment",
            body="Look at this picture",
            attachments=[upload.id],
        )
        assert post.id == "p_with_attach"
        assert post.attachments is not None
        assert len(post.attachments) == 1
        assert post.attachments[0].id == "u_attach_1"
        assert post_route.called


# ============================================================================
# Async tests
# ============================================================================


@respx.mock
@pytest.mark.asyncio
async def test_upload_async_lifecycle(tmp_path: Path) -> None:
    test_file = tmp_path / "async.png"
    test_file.write_bytes(b"ASYNC_BYTES")

    respx.post("http://127.0.0.1:3100/uploads").respond(
        201,
        json=make_mock_upload(id_="u_async_1"),
    )
    del_route = respx.delete("http://127.0.0.1:3100/uploads/u_async_1").respond(204)

    async with AsyncActos(api_key="sec_async_key") as client:
        # Create
        upload = await client.uploads.create(test_file)
        assert upload.id == "u_async_1"

        # Delete
        await client.uploads.delete(upload.id)
        assert del_route.called
