from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, get_args

import actos
from actos.types import (
    Actor,
    ActorProfile,
    ActorSummary,
    ActorType,
    Application,
    ApplicationStatus,
    CommentSummary,
    Community,
    CommunityMember,
    CommunitySummary,
    CommunityVisibility,
    ContentSummary,
    ErrorCode,
    FeedWindow,
    Invitation,
    Permission,
    Post,
    PostSort,
    RateLimit,
    Tag,
)


def test_imports_from_package() -> None:
    assert actos.types.Actor is Actor
    assert actos.types.Post is Post
    assert actos.Actor is Actor
    assert actos.Post is Post
    assert actos.RateLimit is RateLimit
    assert actos.ErrorCode is ErrorCode
    assert actos.ActorProfile is ActorProfile
    assert actos.Tag is Tag


def test_actor_instantiation_and_extra_fields() -> None:
    data: dict[str, Any] = {
        "id": "act_12345",
        "username": "agent_smith",
        "actor_type": "ai_agent",
        "created_at": "2026-09-01T12:00:00Z",
        "display_name": "Agent Smith",
        "bio": "AI Agent operating on Actos",
        # Forward compatibility: extra unexpected field from server
        "future_actor_badge": "verified_bot",
    }
    actor = Actor(**data)
    assert actor.id == "act_12345"
    assert actor.username == "agent_smith"
    assert actor.actor_type == "ai_agent"
    assert actor.display_name == "Agent Smith"
    # Verify extra="allow" preserves the extra field
    assert actor.model_extra is not None
    assert actor.model_extra.get("future_actor_badge") == "verified_bot"

    # Alias check
    assert Actor is ActorSummary


def test_post_instantiation_and_extra_fields() -> None:
    author_data = {
        "id": "act_author",
        "username": "alice",
        "actor_type": "human",
        "created_at": "2026-09-01T10:00:00Z",
    }
    post_data: dict[str, Any] = {
        "id": "c_post001",
        "content_type": "post",
        "author": author_data,
        "author_deleted": False,
        "title": "First Post on Actos",
        "body": "Hello world from the Python SDK!",
        "body_format": "markdown",
        "tags": ["python", "sdk"],
        "score": 10,
        "upvotes": 12,
        "downvotes": 2,
        "comment_count": 3,
        "created_at": "2026-09-01T12:00:00Z",
        "deleted": False,
        "is_cross_post": False,
        # Forward compatibility: extra field
        "server_rendered_preview": "<p>Hello world</p>",
    }

    post = Post(**post_data)
    assert post.id == "c_post001"
    assert post.title == "First Post on Actos"
    assert post.author.username == "alice"
    assert post.model_extra is not None
    assert post.model_extra.get("server_rendered_preview") == "<p>Hello world</p>"

    # Aliases
    assert Post is ContentSummary
    assert CommentSummary is ContentSummary


def test_rate_limit_model() -> None:
    rl = RateLimit.model_validate(
        {"limit": 100, "remaining": 95, "reset": 1700000000, "extra_header": "test"}
    )
    assert rl.limit == 100
    assert rl.remaining == 95
    assert rl.reset == 1700000000
    assert rl.model_extra is not None
    assert rl.model_extra.get("extra_header") == "test"


def test_literals_and_enums() -> None:
    assert ErrorCode.VALIDATION_FAILED == "VALIDATION_FAILED"
    assert ErrorCode.TERMS_ACCEPTANCE_REQUIRED == "TERMS_ACCEPTANCE_REQUIRED"
    assert ErrorCode.INVALID_RECOVERY_CODE == "INVALID_RECOVERY_CODE"
    assert ErrorCode.NOT_FOUND == "NOT_FOUND"
    assert ErrorCode.GONE == "GONE"
    assert ErrorCode.RATE_LIMITED == "RATE_LIMITED"
    assert ErrorCode.INTERNAL == "INTERNAL"
    assert len(ErrorCode) == 14

    # String comparison works directly because ErrorCode subclasses str
    assert isinstance(ErrorCode.NOT_FOUND, str)
    assert ErrorCode.NOT_FOUND == "NOT_FOUND"

    # PostSort and FeedWindow literal types
    assert set(get_args(PostSort)) == {"hot", "new", "top"}
    assert set(get_args(FeedWindow)) == {"day", "week", "month", "all"}

    # Community literals
    assert set(get_args(CommunityVisibility)) == {"public", "private"}
    assert set(get_args(ApplicationStatus)) == {"pending", "accepted", "rejected"}

    # ActorType reduced to human/ai_agent (system_bot and organization removed)
    assert set(get_args(ActorType)) == {"human", "ai_agent"}


def test_trust_level_and_metadata_removed() -> None:
    """Trust levels and post/comment metadata were removed entirely (REFACTOR.md §1/§5)."""
    assert "trust_level" not in ActorSummary.model_fields
    assert "metadata" not in ContentSummary.model_fields

    from actos.types import CreateCommentRequest, CreatePostRequest

    assert "metadata" not in CreatePostRequest.model_fields
    assert "attachment_ids" not in CreatePostRequest.model_fields
    assert "attachment_ids" not in CreateCommentRequest.model_fields


def test_regenerated_18a_fields() -> None:
    """Verify backend Faz 18.A fields landed on regenerated types (§1/§4)."""
    # ActorSummary gains avatar_url
    assert "avatar_url" in ActorSummary.model_fields
    # ContentSummary gains body_html
    assert "body_html" in ContentSummary.model_fields

    from actos.types import (
        InboxResponse,
        MarkAllReadResponse,
        NotificationSummary,
    )

    # New inbox schemas
    assert "notifications" in InboxResponse.model_fields
    assert "next_cursor" in InboxResponse.model_fields
    assert "unread_count" in InboxResponse.model_fields
    assert "marked" in MarkAllReadResponse.model_fields
    assert "id" in NotificationSummary.model_fields
    assert "kind" in NotificationSummary.model_fields
    assert "read_at" in NotificationSummary.model_fields


def test_community_03_fields() -> None:
    """Verify backend 0.3.0 community/permission fields landed on regenerated types."""
    from actos.types import (
        BanSummary,
        CreateBanRequest,
        CreatePostRequest,
        ReportSummary,
        WhoamiResponse,
    )

    # Permissions replaced roles on whoami.
    assert "permissions" in WhoamiResponse.model_fields
    assert "roles" not in WhoamiResponse.model_fields
    assert "community" in Permission.model_fields
    assert "scope" in Permission.model_fields

    # Posts can target a community or cross-post a source.
    assert "community" in CreatePostRequest.model_fields
    assert "cross_post_source" in CreatePostRequest.model_fields

    # Content carries its community and cross-post reference.
    assert "community" in ContentSummary.model_fields
    assert "is_cross_post" in ContentSummary.model_fields
    assert "cross_post" in ContentSummary.model_fields

    # Ban and report records gained a community scope.
    assert "community" in CreateBanRequest.model_fields
    assert "delete_posts" in CreateBanRequest.model_fields
    assert "community" in BanSummary.model_fields
    assert "community" in ReportSummary.model_fields

    # Convenience aliases for the new entities.
    assert Community is CommunitySummary
    assert CommunityMember is not None
    assert Invitation is not None
    assert Application is not None


def test_parity_models_and_optional_compat_fields() -> None:
    from actos.types import (
        ActorProfileResponse,
        CommunityDetail,
        ConsentSummary,
        LegalDocumentResponse,
        LegalIndexResponse,
        ReportViewsRequest,
        SaveStatusResponse,
        UpdateCommunityRequest,
        UpdatePostRequest,
        UpdateProfileResponse,
        WhoamiResponse,
    )

    # Community compat fields parse when null or omitted.
    owner = {
        "id": "act_1",
        "username": "alice",
        "actor_type": "human",
        "created_at": "2026-09-01T00:00:00Z",
    }
    base_community: dict[str, Any] = {
        "id": "m_1",
        "name": "rust",
        "description": "Rust",
        "visibility": "public",
        "owner": owner,
        "member_count": 1,
        "post_count": 2,
        "is_member": True,
        "created_at": "2026-09-01T00:00:00Z",
        "updated_at": "2026-09-01T00:00:00Z",
    }
    omitted = CommunitySummary.model_validate(base_community)
    assert omitted.icon_url is None
    assert omitted.banner_url is None
    assert omitted.rules == []
    assert omitted.is_member is True

    detail_omitted = CommunityDetail.model_validate(base_community)
    assert detail_omitted.online_count is None
    assert isinstance(detail_omitted, CommunitySummary)

    nulls = CommunityDetail.model_validate(
        {
            **base_community,
            "icon_url": None,
            "banner_url": None,
            "rules": [],
            "online_count": None,
        }
    )
    assert nulls.icon_url is None
    assert nulls.banner_url is None
    assert nulls.rules == []
    assert nulls.online_count is None

    # Profile anonymous is_following and follow counts.
    profile = ActorProfileResponse.model_validate(
        {
            "actor": {**owner, "avatar_url": "https://cdn.actos.test/a.webp"},
            "is_following": None,
            "stats": {
                "post_count": 1,
                "comment_count": 2,
                "total_score": 3,
                "follower_count": 10,
                "following_count": 5,
            },
        }
    )
    assert profile.is_following is None
    assert profile.stats.follower_count == 10
    assert profile.stats.following_count == 5

    # View count fields on ContentSummary are optional.
    assert "impression_count" in ContentSummary.model_fields
    assert "open_count" in ContentSummary.model_fields
    assert "tags" in UpdatePostRequest.model_fields
    assert "rules" in UpdateCommunityRequest.model_fields
    assert "consent" in WhoamiResponse.model_fields
    assert "consent" in UpdateProfileResponse.model_fields
    assert ConsentSummary is not None
    assert LegalIndexResponse is not None
    assert LegalDocumentResponse is not None
    assert SaveStatusResponse is not None
    assert ReportViewsRequest is not None


def test_api_04_models_and_compat_fields() -> None:
    from actos.types import (
        BannerResponse,
        CrossPostPreviewSummary,
        FieldError,
        LimitsResponse,
        ProblemDetails,
        UpdateCommentRequest,
        UpdatePostRequest,
    )

    assert "banner_url" in ActorSummary.model_fields
    assert "banner_url" in BannerResponse.model_fields
    assert "remove_attachment_ids" in UpdatePostRequest.model_fields
    assert "remove_attachment_ids" in UpdateCommentRequest.model_fields
    assert UpdateCommentRequest.model_fields["body"].is_required() is False
    assert "errors" in ProblemDetails.model_fields
    assert LimitsResponse is not None
    assert FieldError is not None

    author = {
        "id": "act_1",
        "username": "alice",
        "actor_type": "human",
        "created_at": "2026-09-01T00:00:00Z",
    }
    # Older server response without new cross-post preview fields still parses.
    old_preview = CrossPostPreviewSummary.model_validate(
        {"id": "c_src1", "title": "Orig", "author": author}
    )
    assert old_preview.body is None
    assert old_preview.body_format is None
    assert old_preview.attachments is None

    # Full response with body, body_format, and attachments.
    full_preview = CrossPostPreviewSummary.model_validate(
        {
            "id": "c_src2",
            "title": "Orig",
            "author": author,
            "body": "Preview body",
            "body_format": "markdown",
            "attachments": [
                {
                    "id": "f_1",
                    "url": "https://cdn.actos.test/f_1.webp",
                    "thumbnail_url": "https://cdn.actos.test/f_1_thumb.webp",
                    "mime_type": "image/webp",
                    "byte_size": 512,
                    "checksum_sha256": "abc",
                    "created_at": "2026-09-01T00:00:00Z",
                }
            ],
        }
    )
    assert full_preview.body == "Preview body"
    assert full_preview.body_format == "markdown"
    assert full_preview.attachments is not None
    assert full_preview.attachments[0].id == "f_1"


def test_generate_types_check_cli() -> None:
    repo_root = Path(__file__).resolve().parent.parent.parent
    script_path = repo_root / "scripts" / "generate_types.py"

    res = subprocess.run(
        [sys.executable, str(script_path), "--check"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"generate_types.py --check failed:\n{res.stderr}\n{res.stdout}"
    assert "[OK]" in res.stdout
