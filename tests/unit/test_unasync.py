from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from scripts.unasync import unasync_content


def test_unasync_check_cli() -> None:
    repo_root = Path(__file__).resolve().parent.parent.parent
    script_path = repo_root / "scripts" / "unasync.py"

    res = subprocess.run(
        [sys.executable, str(script_path), "--check"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"unasync.py --check failed:\n{res.stderr}\n{res.stdout}"
    assert "[OK]" in res.stdout


def test_unasync_content_replacements() -> None:
    async_code = """
async def fetch_data():
    async with AsyncClient() as client:
        await asyncio.sleep(1)
        resp = await client.request()
        return resp
"""
    sync_code = unasync_content(async_code)
    assert "def fetch_data():" in sync_code
    assert "with AsyncClient() as client:" in sync_code
    assert "time.sleep(1)" in sync_code
    assert "resp = client.request()" in sync_code
    assert "await" not in sync_code
    assert "async def" not in sync_code
    assert "async with" not in sync_code
