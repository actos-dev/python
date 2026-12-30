#!/usr/bin/env python3
"""Check that every OpenAPI operation is implemented in the Python SDK.

Compares operations in an OpenAPI 3.x JSON spec against `self._transport.request`
calls under `actos/resources/_async/` and a short allowlist of deliberate omissions.

Usage:
    uv run python scripts/check_api_coverage.py [--source <path-or-url>]
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Final

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
DEFAULT_SPEC_PATH: Final[Path] = REPO_ROOT / "openapi.json"
ASYNC_RESOURCES_DIR: Final[Path] = REPO_ROOT / "actos" / "resources" / "_async"
HTTP_METHODS: Final[frozenset[str]] = frozenset(
    {"get", "post", "put", "patch", "delete", "head", "options"}
)
PATH_PARAM_RE: Final[re.Pattern[str]] = re.compile(r"\{[^}]+\}")

DELIBERATE_OMISSIONS: Final[dict[tuple[str, str], str]] = {
    (
        "GET",
        "/communities/{}/banner",
    ): "Binary WebP bytes; fetch the returned banner_url (use client.request for private communities).",
    (
        "GET",
        "/communities/{}/icon",
    ): "Binary WebP bytes; fetch the returned icon_url (use client.request for private communities).",
}


def normalize_path(path: str) -> str:
    """Replace named path parameters (`{name}`) with `{}` for comparison."""
    return PATH_PARAM_RE.sub("{}", path)


def load_spec(source: str) -> dict[str, object]:
    """Load an OpenAPI JSON document from a local file path or HTTP(S) URL."""
    if source.startswith(("http://", "https://")):
        req = urllib.request.Request(source, headers={"User-Agent": "actos-python-coverage-check"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
    else:
        data = json.loads(Path(source).read_text(encoding="utf-8"))

    if not isinstance(data, dict) or not isinstance(data.get("paths"), dict):
        raise ValueError(f"Invalid OpenAPI document from {source}: missing 'paths' object")
    return data


def extract_spec_operations(spec: dict[str, object]) -> set[tuple[str, str]]:
    """Return normalized `(METHOD, path)` pairs for all operations in an OpenAPI spec."""
    paths = spec.get("paths")
    if not isinstance(paths, dict):
        return set()

    ops: set[tuple[str, str]] = set()
    for path, path_item in paths.items():
        if not isinstance(path, str) or not isinstance(path_item, dict):
            continue
        norm_path = normalize_path(path)
        for method in path_item:
            if isinstance(method, str) and method.lower() in HTTP_METHODS:
                ops.add((method.upper(), norm_path))
    return ops


def _extract_path_expr(node: ast.expr) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                parts.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                parts.append("{}")
            else:
                return None
        return "".join(parts)
    return None


def extract_sdk_operations(resources_dir: Path = ASYNC_RESOURCES_DIR) -> set[tuple[str, str]]:
    """Scan async resource modules for `self._transport.request(method, path, ...)` calls."""
    ops: set[tuple[str, str]] = set()
    for py_file in sorted(resources_dir.glob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "request"
                and len(node.args) >= 2
            ):
                method_arg, path_arg = node.args[0], node.args[1]
                if not (isinstance(method_arg, ast.Constant) and isinstance(method_arg.value, str)):
                    continue
                path_str = _extract_path_expr(path_arg)
                if path_str is None:
                    continue
                ops.add((method_arg.value.upper(), normalize_path(path_str)))
    return ops


def check_coverage(
    spec_ops: set[tuple[str, str]],
    sdk_ops: set[tuple[str, str]],
    omissions: dict[tuple[str, str], str] = DELIBERATE_OMISSIONS,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Return `(missing, stale_omissions)` comparing spec operations to SDK + omissions."""
    omission_keys = set(omissions)
    missing = sorted(spec_ops - sdk_ops - omission_keys)
    stale_omissions = sorted((omission_keys & sdk_ops) | (omission_keys - spec_ops))
    return missing, stale_omissions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify every OpenAPI operation is covered by the Python SDK."
    )
    parser.add_argument(
        "--source",
        default=str(DEFAULT_SPEC_PATH),
        help="Path or URL to OpenAPI 3.x JSON document (default: openapi.json)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    spec = load_spec(args.source)
    spec_ops = extract_spec_operations(spec)
    sdk_ops = extract_sdk_operations()
    missing, stale_omissions = check_coverage(spec_ops, sdk_ops)

    has_error = False
    if missing:
        has_error = True
        print("[FAIL] Uncovered OpenAPI operations:", file=sys.stderr)
        for method, path in missing:
            print(f"  - {method} {path}", file=sys.stderr)

    if stale_omissions:
        has_error = True
        print("[FAIL] Stale deliberate omission entries:", file=sys.stderr)
        for method, path in stale_omissions:
            reason = "implemented in SDK" if (method, path) in sdk_ops else "removed from spec"
            print(f"  - {method} {path} ({reason})", file=sys.stderr)

    if has_error:
        sys.exit(1)

    print(
        f"[OK] All {len(spec_ops)} OpenAPI operations are covered "
        f"({len(spec_ops - set(DELIBERATE_OMISSIONS))} implemented, "
        f"{len(DELIBERATE_OMISSIONS)} deliberate omissions)."
    )


if __name__ == "__main__":
    main()
