#!/usr/bin/env python3
"""OpenAPI type generation script for Actos Python SDK.

Generates `actos/types.py` from the Actos OpenAPI 3.1 specification.

Usage:
    uv run python scripts/generate_types.py [--source <path-or-url>] [--check]
"""

from __future__ import annotations

import argparse
import difflib
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Final

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
BACKEND_SPEC_PATH: Final[Path] = (
    REPO_ROOT.parent / "actos-backend" / "docs" / "openapi.json"
).resolve()
LOCAL_SPEC_PATH: Final[Path] = (REPO_ROOT / "openapi.json").resolve()
DEFAULT_OUTPUT_PATH: Final[Path] = REPO_ROOT / "actos" / "types.py"


def resolve_default_source() -> str:
    if "ACTOS_OPENAPI_SOURCE" in os.environ:
        return os.environ["ACTOS_OPENAPI_SOURCE"]
    if BACKEND_SPEC_PATH.exists():
        return str(BACKEND_SPEC_PATH)
    if LOCAL_SPEC_PATH.exists():
        return str(LOCAL_SPEC_PATH)
    return str(BACKEND_SPEC_PATH)


HEADER_BANNER: Final[str] = """\
# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR — ELLE DÜZENLEMEYİNİZ.
# Kaynak: Actos OpenAPI 3.1 Spec
# Üretim: uv run python scripts/generate_types.py
"""

CONVENIENCE_SNIPPET: Final[str] = """\


# ============================================================================
# Convenience types and resource aliases
# ============================================================================

ActorType = Literal["human", "ai_agent"]
PostSort = Literal["hot", "new", "top"]
FeedWindow = Literal["day", "week", "month", "all"]
CommunityVisibility = Literal["public", "private"]
ApplicationStatus = Literal["pending", "accepted", "rejected"]
LegalDocumentSlug = Literal["terms", "privacy", "cookies", "rules"]
LegalLang = Literal["tr", "en"]


class RateLimit(BaseModel):
    \"\"\"Rate limit information extracted from response headers.\"\"\"

    model_config = ConfigDict(
        extra="allow",
    )

    limit: int
    remaining: int
    reset: int


Actor = ActorSummary
ActorProfile = ActorProfileResponse
ApiKey = ApiKeySummary
Post = ContentSummary
Comment = ContentSummary
CommentSummary = ContentSummary
CommentDetail = CommentDetailResponse
CommentNode = CommentNodeResponse
Tag = TagSummary
Attachment = UploadResponse
Report = ReportSummary
Ban = BanSummary
AdminAction = AdminActionSummary
Community = CommunitySummary
CommunityMember = CommunityMemberSummary
Invitation = InvitationSummary
Application = ApplicationSummary
Permission = PermissionSummary


class HealthResponse(BaseModel):
    \"\"\"Health status response.\"\"\"

    model_config = ConfigDict(
        extra="allow",
    )
    status: str


class MetaVersionResponse(BaseModel):
    \"\"\"Combined SDK and server version information.\"\"\"

    model_config = ConfigDict(
        extra="allow",
    )
    sdk: str
    server: Version | None = None
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Pydantic v2 models from OpenAPI spec.")
    parser.add_argument(
        "--source",
        default=resolve_default_source(),
        help="Path or URL to OpenAPI 3.1 spec (default: ../actos-backend/docs/openapi.json or openapi.json)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path to write generated types (default: actos/types.py)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check whether current types.py is up-to-date without modifying it",
    )
    return parser.parse_args()


def generate_code(source: str) -> str:
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        cmd = [
            sys.executable,
            "-m",
            "datamodel_code_generator",
            "--input-file-type",
            "openapi",
            "--output-model-type",
            "pydantic_v2.BaseModel",
            "--target-python-version",
            "3.10",
            "--extra-fields",
            "allow",
            "--disable-timestamp",
            "--use-subclass-enum",
            "--use-annotated",
            "--formatters",
            "ruff-check",
            "ruff-format",
            "--custom-file-header",
            HEADER_BANNER,
            "--custom-file-header-mode",
            "replace",
            "--output",
            str(tmp_path),
        ]

        if source.startswith(("http://", "https://")):
            cmd.extend(["--url", source])
        else:
            source_path = Path(source).resolve()
            if not source_path.exists():
                raise FileNotFoundError(
                    f"OpenAPI spec file not found at: {source_path}\n"
                    f"Ensure actos-backend/docs/openapi.json exists or provide --source."
                )
            cmd.extend(["--input", str(source_path)])

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            sys.stderr.write(result.stderr)
            sys.stderr.write(result.stdout)
            raise RuntimeError(f"datamodel-codegen failed with exit code {result.returncode}")

        generated = tmp_path.read_text(encoding="utf-8")

        # Ensure typing.Literal is imported at the top
        if "from typing import " in generated:
            generated = generated.replace("from typing import ", "from typing import Literal, ", 1)
        else:
            generated = generated.replace(
                "from __future__ import annotations\n",
                "from __future__ import annotations\n\nfrom typing import Literal\n",
                1,
            )

        full_code = generated + CONVENIENCE_SNIPPET
        tmp_path.write_text(full_code, encoding="utf-8")

        # Format with ruff first so model fields have a canonical layout
        subprocess.run(
            [sys.executable, "-m", "ruff", "check", "--fix", str(tmp_path)],
            capture_output=True,
            check=True,
        )
        subprocess.run(
            [sys.executable, "-m", "ruff", "format", str(tmp_path)],
            capture_output=True,
            check=True,
        )

        # Keep newly added community fields optional with safe defaults so
        # responses from older servers or partial fixtures without them still parse.
        formatted = tmp_path.read_text(encoding="utf-8")
        compat_replacements = [
            (
                "    banner_url: Annotated[\n"
                "        str | None,\n"
                '        Field(description="The community banner URL, or null if unset or hidden."),\n'
                "    ]\n",
                "    banner_url: Annotated[\n"
                "        str | None,\n"
                '        Field(description="The community banner URL, or null if unset or hidden."),\n'
                "    ] = None\n",
            ),
            (
                "    icon_url: Annotated[\n"
                "        str | None,\n"
                '        Field(description="The community icon URL, or null if unset or hidden."),\n'
                "    ]\n",
                "    icon_url: Annotated[\n"
                "        str | None,\n"
                '        Field(description="The community icon URL, or null if unset or hidden."),\n'
                "    ] = None\n",
            ),
            (
                "    rules: Annotated[\n"
                "        list[CommunityRule],\n"
                '        Field(description="In display order. Empty when there are no rules or they are hidden."),\n'
                "    ]\n",
                "    rules: Annotated[\n"
                "        list[CommunityRule],\n"
                '        Field(description="In display order. Empty when there are no rules or they are hidden."),\n'
                "    ] = Field(default_factory=list)\n",
            ),
            (
                "    online_count: Annotated[\n"
                "        int | None,\n"
                "        Field(\n"
                '            description="Distinct viewers in the last 15 minutes. Null when unavailable or hidden.",\n'
                "            ge=0,\n"
                "        ),\n"
                "    ]\n",
                "    online_count: Annotated[\n"
                "        int | None,\n"
                "        Field(\n"
                '            description="Distinct viewers in the last 15 minutes. Null when unavailable or hidden.",\n'
                "            ge=0,\n"
                "        ),\n"
                "    ] = None\n",
            ),
        ]
        for target, replacement in compat_replacements:
            if target in formatted:
                formatted = formatted.replace(target, replacement, 1)

        tmp_path.write_text(formatted, encoding="utf-8")
        subprocess.run(
            [sys.executable, "-m", "ruff", "format", str(tmp_path)],
            capture_output=True,
            check=True,
        )

        return tmp_path.read_text(encoding="utf-8")
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def main() -> None:
    args = parse_args()
    new_code = generate_code(args.source)

    output_path = args.output.resolve()

    if args.check:
        if not output_path.exists():
            print(f"[ERROR] Target file does not exist: {output_path}", file=sys.stderr)
            sys.exit(1)

        current_code = output_path.read_text(encoding="utf-8")
        if current_code == new_code:
            print(f"[OK] {output_path} is up-to-date.")
            sys.exit(0)
        else:
            diff = difflib.unified_diff(
                current_code.splitlines(keepends=True),
                new_code.splitlines(keepends=True),
                fromfile=str(output_path),
                tofile="generated",
            )
            print("[FAIL] Generated types differ from committed types.py:", file=sys.stderr)
            sys.stderr.writelines(diff)
            sys.exit(1)
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(new_code, encoding="utf-8")
        print(f"[SUCCESS] Successfully generated types at: {output_path}")


if __name__ == "__main__":
    main()
