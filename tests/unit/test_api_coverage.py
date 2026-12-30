from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from scripts.check_api_coverage import (
    check_coverage,
    extract_spec_operations,
    normalize_path,
)


def test_api_coverage_cli_passes() -> None:
    repo_root = Path(__file__).resolve().parent.parent.parent
    script_path = repo_root / "scripts" / "check_api_coverage.py"

    res = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"check_api_coverage.py failed:\n{res.stderr}\n{res.stdout}"
    assert "[OK]" in res.stdout


def test_check_coverage_detects_missing_and_stale() -> None:
    spec = {
        "paths": {
            "/posts/{id}": {"get": {}, "delete": {}},
            "/docs/agent": {"get": {}},
        }
    }
    spec_ops = extract_spec_operations(spec)
    assert spec_ops == {
        ("GET", "/posts/{}"),
        ("DELETE", "/posts/{}"),
        ("GET", "/docs/agent"),
    }

    sdk_ops = {("GET", "/posts/{}")}
    omissions = {
        ("DELETE", "/posts/{}"): "test omission",
        ("GET", "/old"): "removed endpoint",
    }

    missing, stale = check_coverage(spec_ops, sdk_ops, omissions)
    assert missing == [("GET", "/docs/agent")]
    assert stale == [("GET", "/old")]


def test_normalize_path() -> None:
    assert normalize_path("/communities/{name}/members/{username}") == "/communities/{}/members/{}"
