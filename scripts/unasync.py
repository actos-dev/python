#!/usr/bin/env python3
"""Unasync script for Actos Python SDK.

Transforms async source files under `_async/` into sync counterparts under `_sync/`:
  - `actos/_transport/_async.py` -> `actos/_transport/_sync.py`
  - `actos/resources/_async/` -> `actos/resources/_sync/`

Usage:
    uv run python scripts/unasync.py [--check]
"""

from __future__ import annotations

import argparse
import difflib
import re
import subprocess
import sys
from pathlib import Path
from typing import Final

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent

HEADER_BANNER: Final[str] = """\
# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.
"""

REPLACEMENTS: Final[list[tuple[str, str]]] = [
    (r"\basync def\b", "def"),
    (r"\bawait asyncio\.sleep\b", "time.sleep"),
    (r"\bawait\s+", ""),
    (r"\basync for\b", "for"),
    (r"\basync with\b", "with"),
    (r"\b__aenter__\b", "__enter__"),
    (r"\b__aexit__\b", "__exit__"),
    (r"\baclose\b", "close"),
    (r"\bAsyncIterator\b", "Iterator"),
    (r"\bAsyncIterable\b", "Iterable"),
    (r"\bimport asyncio\b", "import time"),
    (r"\bAsyncTransport\b", "SyncTransport"),
    (r"\bAsyncPaginator\b", "SyncPaginator"),
    (r"\bAsyncActos\b", "Actos"),
    (r"\bhttpx\.AsyncClient\b", "httpx.Client"),
    (r"\._async\b", "._sync"),
    (r"/_async\b", "/_sync"),
    (r"\b_async\b", "_sync"),
    (r"Asynchronous", "Synchronous"),
    (r"asynchronous", "synchronous"),
]


def unasync_content(content: str) -> str:
    res = content
    for pattern, repl in REPLACEMENTS:
        res = re.sub(pattern, repl, res)

    if not res.startswith(HEADER_BANNER.strip()):
        res = f"{HEADER_BANNER}\n{res}"

    return res


def format_code(code: str) -> str:
    proc = subprocess.run(
        [sys.executable, "-m", "ruff", "format", "-"],
        input=code,
        text=True,
        capture_output=True,
        check=True,
    )
    formatted = proc.stdout
    proc_check = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--fix", "-"],
        input=formatted,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc_check.returncode == 0:
        return proc_check.stdout
    return formatted


def get_file_pairs() -> list[tuple[Path, Path]]:
    pairs: list[tuple[Path, Path]] = []

    # 1. Transport
    transport_async = REPO_ROOT / "actos" / "_transport" / "_async.py"
    transport_sync = REPO_ROOT / "actos" / "_transport" / "_sync.py"
    pairs.append((transport_async, transport_sync))

    # 2. Resources
    resources_async_dir = REPO_ROOT / "actos" / "resources" / "_async"
    resources_sync_dir = REPO_ROOT / "actos" / "resources" / "_sync"

    if resources_async_dir.exists():
        for src_file in sorted(resources_async_dir.rglob("*.py")):
            rel_path = src_file.relative_to(resources_async_dir)
            dst_file = resources_sync_dir / rel_path
            pairs.append((src_file, dst_file))

    return pairs


def main() -> None:
    parser = argparse.ArgumentParser(description="Transform async code into sync code.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check if generated sync files match current files on disk",
    )
    args = parser.parse_args()

    pairs = get_file_pairs()
    has_diff = False

    for src_path, dst_path in pairs:
        if not src_path.exists():
            continue

        raw_src = src_path.read_text(encoding="utf-8")
        unasync_src = unasync_content(raw_src)
        formatted_dst = format_code(unasync_src)

        if args.check:
            if not dst_path.exists():
                print(f"[FAIL] Missing sync file: {dst_path}", file=sys.stderr)
                has_diff = True
                continue

            current_dst = dst_path.read_text(encoding="utf-8")
            if current_dst != formatted_dst:
                diff = difflib.unified_diff(
                    current_dst.splitlines(keepends=True),
                    formatted_dst.splitlines(keepends=True),
                    fromfile=str(dst_path),
                    tofile="generated",
                )
                print(f"[FAIL] Differences found in {dst_path}:", file=sys.stderr)
                sys.stderr.writelines(diff)
                has_diff = True
        else:
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            dst_path.write_text(formatted_dst, encoding="utf-8")
            print(f"[OK] Generated: {dst_path}")

    if args.check:
        if has_diff:
            print(
                "[ERROR] Sync files are not up-to-date. Run `uv run python scripts/unasync.py`.",
                file=sys.stderr,
            )
            sys.exit(1)
        else:
            print("[OK] All sync files are up-to-date.")
            sys.exit(0)


if __name__ == "__main__":
    main()
