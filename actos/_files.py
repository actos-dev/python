"""Helpers for normalizing user-supplied file inputs into multipart-ready tuples.

Shared by every resource that sends files over multipart (post creation, comment
creation, and actor avatars) so the path/bytes/stream handling logic lives in one
place instead of being duplicated across `actos/resources/_async/` and
`actos/resources/_sync/`. Contains no async code, so it is not part of the
`scripts/unasync.py` mirror and is imported as-is by both variants.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import BinaryIO

FileInput = str | os.PathLike[str] | bytes | BinaryIO
FileTuple = tuple[str, bytes] | tuple[str, bytes, str]


def normalize_file(
    file: FileInput,
    *,
    filename: str | None = None,
    content_type: str | None = None,
) -> FileTuple:
    """Normalize a path, raw bytes, or a binary stream into an httpx-ready file tuple.

    Accepts 3 types of inputs for `file`:
    1. `str` or `os.PathLike`: local filesystem path.
    2. `bytes`: raw file bytes in memory.
    3. Binary file-like object: any object with a `.read()` method (e.g. `io.BytesIO`).

    Args:
        file: File path, bytes, or binary stream to normalize.
        filename: Optional filename override. If omitted, resolved from path/stream or defaults to "upload.bin".
        content_type: Optional MIME content type override (e.g. "image/png"). If omitted, detected by server.

    Returns:
        A `(filename, bytes)` or `(filename, bytes, content_type)` tuple ready to
        pass to httpx's `files=` parameter.

    Raises:
        TypeError: If input is not a path, bytes, or readable binary stream.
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

    if content_type is not None:
        return (resolved_filename, file_bytes, content_type)
    return (resolved_filename, file_bytes)
