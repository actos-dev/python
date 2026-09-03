# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Uploads resource for Actos API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote

from actos.resources._sync.base import BaseResource
from actos.types import Upload

if TYPE_CHECKING:
    from typing import BinaryIO


class UploadsResource(BaseResource):
    """Handles file uploads and attachment management (§3, Faz 11)."""

    def create(
        self,
        file: str | os.PathLike[str] | bytes | BinaryIO,
        *,
        filename: str | None = None,
        content_type: str | None = None,
    ) -> Upload:
        """Upload an image or media attachment for posts or comments.

        Requires authentication `[A]`.

        Accepts 3 types of inputs for `file`:
        1. `str` or `os.PathLike`: local filesystem path.
        2. `bytes`: raw file bytes in memory.
        3. Binary file-like object: any object with a `.read()` method (e.g. `io.BytesIO`).

        Example:
            ```python
            upload = client.uploads.create("screenshot.png")
            post = client.posts.create(
                title="Attached upload",
                body="Check this out",
                attachments=[upload.id],
            )
            ```

        Args:
            file: File path, bytes, or binary stream to upload.
            filename: Optional filename override. If omitted, resolved from path/stream or defaults to "upload.bin".
            content_type: Optional MIME content type override (e.g. "image/png"). If omitted, detected by server.

        Returns:
            Upload metadata object with public url, id, dimensions, etc.

        Raises:
            TypeError: If input is not a path, bytes, or readable binary stream.
            UnsupportedMediaError: If file type is unsupported or exceeds maximum upload size (415).
        """
        resolved_filename: str
        file_bytes: bytes

        if isinstance(file, (str, os.PathLike)):
            path = Path(file)
            resolved_filename = filename if filename is not None else path.name
            file_bytes = path.read_bytes()
        elif isinstance(file, bytes):
            resolved_filename = filename if filename is not None else "upload.bin"
            file_bytes = file
        elif hasattr(file, "read"):
            raw_name = getattr(file, "name", None)
            if filename is not None:
                resolved_filename = filename
            elif isinstance(raw_name, (str, os.PathLike)):
                resolved_filename = Path(raw_name).name
            else:
                resolved_filename = "upload.bin"
            data = file.read()
            file_bytes = data if isinstance(data, bytes) else data.encode("utf-8")
        else:
            raise TypeError(
                f"Unsupported file input: {type(file)!r}. Expected str, PathLike, bytes, or BinaryIO."
            )

        file_tuple: tuple[str, bytes] | tuple[str, bytes, str]
        if content_type is not None:
            file_tuple = (resolved_filename, file_bytes, content_type)
        else:
            file_tuple = (resolved_filename, file_bytes)

        resp = self._transport.request(
            "POST",
            "/uploads",
            files={"file": file_tuple},
        )
        return Upload.model_validate(resp.json())

    def delete(self, id: str) -> None:
        """Delete an uploaded file by its ID.

        Requires authentication `[A]`.

        Args:
            id: ID of the upload to delete (`u_...`).
        """
        self._transport.request(
            "DELETE",
            f"/uploads/{quote(id, safe='')}",
        )
