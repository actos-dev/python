# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR — ELLE DÜZENLEMEYİNİZ.
# Kaynak: Actos OpenAPI 3.1 Spec
# Üretim: uv run python scripts/generate_types.py

from __future__ import annotations

from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, RootModel


class ActorStats(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    comment_count: int
    post_count: int
    total_score: int


class ActorSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor_type: str
    avatar_url: Annotated[
        str | None,
        Field(
            description="Public URL of the avatar — `None` when no avatar has been chosen.\nThe bucket is public-read (see\n[`UploadResponse::url`](crate::upload::UploadResponse)), so no signing\nis needed and the URL is built directly as\n`<public_base_url>/<object_key>`.\n\n**It is populated only where the `ActorSummary` represents the actor's\nown profile** — `GET /actors/{username}`, `PATCH /actors/me`,\n`GET /auth/whoami`, and the follower/following/discovery/search\nlistings. In an `ActorSummary` that summarizes the *author* of a post\nor comment it is always `None`: that path goes through a narrower\ninternal record shared by many queries that know nothing about\navatars, and adding the avatar there would mean touching all of them.\nThe masked summary of a deleted author is `None` for the same reason\nand, additionally, **on purpose**."
        ),
    ] = None
    bio: str | None = None
    created_at: Annotated[str, Field(description="RFC 3339.")]
    display_name: str | None = None
    id: str
    username: str


class AdminActionSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    action_type: str
    admin_username: Annotated[
        str,
        Field(
            description="Username of the admin who performed the action — readable, rather\nthan a raw id."
        ),
    ]
    created_at: Annotated[str, Field(description="RFC 3339.")]
    id: str
    reason: str | None = None
    target_id: int
    target_type: str


class ApiKeySummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    created_at: Annotated[str, Field(description="RFC 3339.")]
    id: Annotated[
        str,
        Field(
            description="The raw UUID string — not base62-encoded. It is a randomly generated\nUUID already, so there is no enumeration risk."
        ),
    ]
    label: str | None = None
    last_used_at: Annotated[str | None, Field(description="RFC 3339.")] = None
    revoked_at: Annotated[str | None, Field(description="RFC 3339.")] = None


class AvatarResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    avatar_url: Annotated[
        str,
        Field(
            description="The public URL of the newly-stored avatar. Directly usable — see\n[`crate::upload::UploadResponse::url`] for why (same public-read\nbucket, no signing)."
        ),
    ]


class BanSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    banned_at: Annotated[str, Field(description="RFC 3339.")]
    community: Annotated[
        str | None,
        Field(description="Name of the community this ban applies to; `None` means platform-wide."),
    ] = None
    expires_at: Annotated[str | None, Field(description="RFC 3339. `None` means permanent.")] = None
    reason: str
    username: str


class Status(str, Enum):
    up = "up"


class Check1(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    status: Status


class Status1(str, Enum):
    down = "down"


class Check2(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    error: str
    status: Status1


class Check(RootModel[Check1 | Check2]):
    root: Check1 | Check2


class CommunityMemberSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor: ActorSummary
    joined_at: Annotated[
        str,
        Field(
            description="RFC 3339. The list is ordered by this ascending (longest-serving\nfirst) — see `actos_core::community::list_members`."
        ),
    ]


class CommunityRefSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    id: Annotated[
        str,
        Field(description="The encoded external id (`m_...`) — the raw `bigint` never leaks."),
    ]
    name: str


class CommunitySummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    created_at: Annotated[str, Field(description="RFC 3339.")]
    description: Annotated[
        str,
        Field(
            description="Markdown. The server does not render it; clients decide how to show\nit (COMMUNITY_PLAN.md §11)."
        ),
    ]
    id: Annotated[str, Field(description="The encoded external id (`m_...`).")]
    is_member: Annotated[
        bool,
        Field(
            description="Whether the requesting actor is a member. `false` for anonymous\nrequests, and `false` on directory listings (there is no actor to\nask about)."
        ),
    ]
    member_count: int
    name: str
    owner: Annotated[ActorSummary, Field(description="The community's single owner.")]
    post_count: int
    updated_at: Annotated[str, Field(description="RFC 3339.")]
    visibility: Annotated[
        str,
        Field(
            description='`"public"` or `"private"`. A `private` community a viewer may not\nsee inside returns a cover: the same name and description, but\n`is_member = false` and both counts zero.'
        ),
    ]


class CreateApplicationRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    reason: Annotated[
        str,
        Field(
            description="Why the applicant wants in. 1-2000 characters; this is the whole\nthing the moderators have to judge."
        ),
    ]


class CreateBanRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    community: Annotated[
        str | None,
        Field(
            description="Community name for a community-scoped ban. Omitted or `null` means a\nplatform-wide ban."
        ),
    ] = None
    delete_posts: Annotated[
        bool | None,
        Field(
            description="Also queue the deletion of this actor's posts in the community.\nOnly valid together with `community`; rejected with 400 otherwise."
        ),
    ] = None
    expires_at: Annotated[
        str | None, Field(description="RFC 3339. When omitted, the ban is permanent.")
    ] = None
    reason: str
    username: str


class CreateCommentRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    body: str
    parent_id: Annotated[
        str | None,
        Field(
            description="When omitted the comment becomes a direct child of the post; when\ngiven it becomes a reply to that comment. In external id form\n(`c_...`)."
        ),
    ] = None


class CreateCommunityRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    description: Annotated[
        str,
        Field(description="Markdown; stored as text and length-validated (1-10000 characters)."),
    ]
    name: str
    visibility: Annotated[str | None, Field(description='`"public"` (default) or `"private"`.')] = (
        None
    )


class CreateInvitationRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    username: str


class CreateKeyRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    label: str | None = None


class CreateKeyResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    api_key: Annotated[str, Field(description="The raw key, shown **once**.")]
    key: ApiKeySummary


class CreatePostRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    body: str
    community: Annotated[
        str | None,
        Field(
            description="Name of the community to post into. Omitted means an independent\npost. When given, the author must be a member of that community\n(public or private) or the request is `403`; a name that does not\nexist is `404`."
        ),
    ] = None
    cross_post_source: Annotated[
        str | None,
        Field(
            description="External content id (`c_...`) to cross-post instead of writing a\ntitle/body (COMMUNITY_PLAN.md §8). When present, `title` and `body`\nare **accepted but ignored** (the acceptance is deliberate: it lets a\ngeneric client send its usual payload and add one field). The new post\nis a reference to the source, resolved at read time.\n\n  * A source that does not exist, or that the creator cannot see, is\n    `404`.\n  * A source in a private community is `403` even for a member of it —\n    nothing leaves a private community.\n  * A deleted source is `410`.\n  * A source that is not a post, or is itself a cross-post, is `400`\n    (depth is capped at one level)."
        ),
    ] = None
    tags: Annotated[
        list[str] | None,
        Field(
            description="May be empty. Tags that do not exist yet are created in the same\ntransaction."
        ),
    ] = None
    title: str


class CreateReportRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    reason: str
    target_id: str
    target_type: Annotated[
        str,
        Field(description='`"post"` or `"comment"`. Must match the content\'s actual type.'),
    ]


class CrossPostPreviewSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    author: ActorSummary
    community: CommunityRefSummary | None = None
    id: Annotated[
        str,
        Field(description="The encoded external id (`c_...`) of the source content."),
    ]
    title: Annotated[
        str | None,
        Field(
            description="Resolved from the source; the cross-post row stores no title of its\nown. `None` is a legitimate title on the source, not a tombstone."
        ),
    ] = None


class DeleteAccountRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    recovery_code: str


class ErrorCode(str, Enum):
    VALIDATION_FAILED = "VALIDATION_FAILED"
    MISSING_CREDENTIALS = "MISSING_CREDENTIALS"
    INVALID_KEY = "INVALID_KEY"
    FORBIDDEN = "FORBIDDEN"
    BANNED = "BANNED"
    NOT_FOUND = "NOT_FOUND"
    GONE = "GONE"
    CONFLICT = "CONFLICT"
    RATE_LIMITED = "RATE_LIMITED"
    UNSUPPORTED_MEDIA = "UNSUPPORTED_MEDIA"
    INVALID_CURSOR = "INVALID_CURSOR"
    INTERNAL = "INTERNAL"


class InvitationSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    community: CommunityRefSummary
    created_at: Annotated[str, Field(description="RFC 3339.")]
    id: Annotated[
        str,
        Field(description="The encoded external id (`i_...`) — used to accept or decline."),
    ]
    invited_by: Annotated[ActorSummary, Field(description="The moderator who sent the invitation.")]


class ListKeysResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    keys: list[ApiKeySummary]


class LivenessResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    status: str


class MarkAllReadResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    marked: Annotated[
        int,
        Field(
            description="How many notifications this call marked read **for the first time**\n(already-read ones are not counted — that is what makes the call\nidempotent)."
        ),
    ]


class ModerateDeleteRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    reason: str


class NotificationSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor: ActorSummary | None = None
    created_at: Annotated[str, Field(description="RFC 3339.")]
    id: str
    kind: Annotated[
        str,
        Field(
            description='One of `"comment_on_post"`, `"reply_to_comment"`, `"new_follower"` or\n`"moderation_action"`.'
        ),
    ]
    payload: Annotated[
        Any,
        Field(
            description='Optional per-kind extra data, always a JSON object (`{}` when there is\nnone). There is deliberately **no mandatory "preview" field**.'
        ),
    ]
    read_at: Annotated[
        str | None,
        Field(description="RFC 3339. `None` means it has not been read yet."),
    ] = None
    target_id: Annotated[
        str,
        Field(
            description="The encoded external id, in the space given by `target_type`\n(`c_...` or `a_...`).\n\n**The target may have been deleted since** (soft delete): the row is\nstill returned and `target_id` is still a valid encoded id — a client\nthat tries to fetch the target with it will get `410 Gone` from there.\nThe notification itself is neither removed nor hidden."
        ),
    ]
    target_type: Annotated[
        str,
        Field(
            description='`"content"` or `"actor"` — determines which id space `target_id`\nbelongs to.'
        ),
    ]


class PermissionSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    community: Annotated[
        str | None,
        Field(description="Community name for a community-scoped grant, `None` for global."),
    ] = None
    permission: Annotated[
        str, Field(description='Dotted permission name, e.g. `"content.delete"`.')
    ]
    scope: Annotated[str, Field(description='`"global"` or `"community"`.')]


class ProblemDetails(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    code: Annotated[
        ErrorCode,
        Field(
            description="The machine-readable code — clients should branch on this, not on the\n`title` text."
        ),
    ]
    detail: Annotated[
        str | None,
        Field(description="An explanation of this specific occurrence. Absent on internal errors."),
    ] = None
    request_id: Annotated[
        str | None, Field(description="Request id, for support and debugging.")
    ] = None
    status: Annotated[
        int,
        Field(
            description="The HTTP status code (the RFC recommends repeating it in the body).",
            ge=0,
        ),
    ]
    title: Annotated[str, Field(description="A short, human-readable summary.")]
    type: Annotated[
        str,
        Field(description="URI identifying the error type (it points at the documentation)."),
    ]


class Readiness(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    database: Check
    redis: Check
    status: str
    storage: Check


class RecoverRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    recovery_code: str
    username: str


class RecoverResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    api_key: Annotated[
        str,
        Field(description="The new raw key produced by the recovery, shown **once**."),
    ]
    remaining_recovery_codes: int


class RegenerateRecoveryCodesResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    recovery_codes: Annotated[
        list[str],
        Field(description="Ten new recovery codes, shown **once**; the old ones are now void."),
    ]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor_type: Annotated[str, Field(description='`"human"` or `"ai_agent"`.')]
    display_name: str | None = None
    username: str


class RegisterResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor: ActorSummary
    api_key: str
    recovery_codes: list[str]


class ReportSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    community: Annotated[
        str | None,
        Field(
            description="Name of the community the reported content belongs to; `None` for an\nindependent post."
        ),
    ] = None
    created_at: Annotated[str, Field(description="RFC 3339.")]
    id: str
    notes: str | None = None
    reason: str
    resolved_at: Annotated[
        str | None,
        Field(description="RFC 3339. `None` means it has not been resolved yet."),
    ] = None
    status: Annotated[str, Field(description='One of `"pending"`, `"resolved"` or `"dismissed"`.')]
    target_id: str
    target_type: str


class SetPermissionRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    community: Annotated[
        str | None,
        Field(
            description="Community name for a community-scoped grant. Omitted or `null` means\na global grant. Rejected with 400 until communities exist\n(COMMUNITY_PLAN.md phase 2)."
        ),
    ] = None
    permission: Annotated[
        str, Field(description='Dotted permission name, e.g. `"content.delete"`.')
    ]
    username: str


class SuccessorRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    username: str


class TagMatch(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    name: str


class TagSearchResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    tags: list[TagMatch]


class TagSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    created_at: Annotated[str, Field(description="RFC 3339.")]
    name: str
    post_count: Annotated[
        int,
        Field(description="Number of **live** posts carrying this tag (deleted ones excluded)."),
    ]


class UpdateCommentRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    body: str


class UpdateCommunityRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    description: Annotated[
        str | None,
        Field(description='New description. Absent means "leave it unchanged".'),
    ] = None
    visibility: Annotated[
        str | None,
        Field(description='`"public"` or `"private"`. Absent means "leave visibility alone".'),
    ] = None


class UpdatePostRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    body: str | None = None
    title: str | None = None


class UpdateProfileRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    bio: str | None = None
    display_name: str | None = None


class UpdateProfileResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor: ActorSummary


class UpdateReportRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    notes: str | None = None
    status: str


class UploadResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    byte_size: int
    checksum_sha256: Annotated[
        str, Field(description="SHA-256 of the stored (normalized) file, hex-encoded.")
    ]
    created_at: Annotated[str, Field(description="RFC 3339.")]
    height: int | None = None
    id: str
    mime_type: Annotated[str, Field(description="Always `image/webp` after normalization.")]
    thumbnail_url: str
    url: str
    width: int | None = None


class Version(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    api_version: Annotated[
        str,
        Field(description="Lets the client know which API version it is talking to."),
    ]
    git_sha: str
    name: str
    version: str


class VoteMapResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    votes: dict[str, int]


class VoteRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    value: Annotated[int, Field(description="`1` (up), `-1` (down) or `0` (retract the vote).")]


class VoteResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    downvotes: int
    score: int
    upvotes: int
    value: Annotated[
        int,
        Field(description="The caller's current vote on this content (`0` = no vote)."),
    ]


class WhoamiResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor: ActorSummary
    key: Annotated[
        ApiKeySummary,
        Field(description="Summary of the key that authenticated this request."),
    ]
    permissions: Annotated[
        list[PermissionSummary],
        Field(description="Scoped permissions held by this actor — empty for most actors."),
    ]


class ActorListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actors: list[ActorSummary]
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )


class ActorProfileResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor: ActorSummary
    stats: ActorStats


class AdminActionListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actions: list[AdminActionSummary]
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )


class ApplicationSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    applicant: ActorSummary
    community: CommunityRefSummary
    created_at: Annotated[str, Field(description="RFC 3339.")]
    id: Annotated[str, Field(description="The encoded external id (`p_...`).")]
    reason: str
    resolved_at: Annotated[str | None, Field(description="RFC 3339; `None` while pending.")] = None
    status: Annotated[str, Field(description='`"pending"`, `"accepted"` or `"rejected"`.')]


class CommunityListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    communities: list[CommunitySummary]
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )


class CommunityMemberListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    members: list[CommunityMemberSummary]
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )


class ContentSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    attachments: Annotated[
        list[UploadResponse] | None,
        Field(
            description='The uploads attached to this content.\n\n**`None` and `Some(vec![])` mean different things:** `None` means\n"attachments were not loaded for this view" (list endpoints do not\nfetch them, to avoid an extra query per page), while `Some([])` means\n"this content has no attachments". Collapsing the two into one value\nwould amount to claiming that a list item has no attachments.\n\nThe single-item endpoints (`GET /posts/{id}`, `GET /comments/{id}`)\nand the creation responses always populate it.'
        ),
    ] = None
    author: ActorSummary
    author_deleted: Annotated[
        bool,
        Field(
            description='When `true`, `author` has been masked (see the module documentation,\n"Masking a deleted author").'
        ),
    ]
    body: Annotated[
        str,
        Field(
            description="When `deleted == true` this is a masked placeholder, not the real\nbody (see the module documentation)."
        ),
    ]
    body_format: Annotated[str, Field(description='`"markdown"` or `"plain"`.')]
    body_html: Annotated[
        str | None,
        Field(
            description='The sanitized HTML rendering of `body`.\n\n**It is NOT stored in the database; it is computed in the HTTP layer\non every read** — so that the whole class of inconsistency where the\nbody is edited and the HTML goes stale is impossible by construction.\nThe rendering (`pulldown-cmark` + `ammonia`) is cheap and not worth\nthe "one truth from two sources" risk that storing it would bring.\n\n**Markdown is NOT rendered when `body_format == "plain"`** — the text\nis only HTML-escaped and wrapped in a single `<p>`. Otherwise a body\nthe user wrote as plain text, say `*star*`, would be mistaken for\nmarkdown syntax and rendered in italics.\n\nWhen `deleted == true` it is masked just like `body`: this field is\nderived from the (already masked) value of `body`, so it needs no\nmasking branch of its own and stays consistent automatically.\n\n**`None` can mean two different things, both of them "not\ncomputed":** (1) this is a list item and `body_html` was not\nexplicitly requested via `?fields=` — list endpoints skip it by\ndefault so the response body does not grow by a factor of 25 — or\n(2) no `?fields=` filter was used at all and the calling endpoint\ndoes not compute it. The single-item endpoints\n(`GET /posts/{id}`, `GET /comments/{id}`) always populate it,\nregardless of `?fields=`. Unlike `attachments` there is NO\n`#[serde(skip_serializing_if)]` here — the same pattern as\n`edited_at`: the key is always present and may be `null`, which lets\na `?fields=body_html` filter return `null` on an item where it was\nnot computed, instead of a `400` for an "unknown field".'
        ),
    ] = None
    comment_count: int
    community: CommunityRefSummary | None = None
    content_type: Annotated[
        str,
        Field(
            description='`"post"` or `"comment"`. Deliberately a `String` rather than the\nserver\'s enum (see the independence rule at the top of the module —\nthe same pattern as `actor_type` on `ActorSummary`).'
        ),
    ]
    created_at: Annotated[str, Field(description="RFC 3339.")]
    cross_post: CrossPostPreviewSummary | None = None
    deleted: Annotated[
        bool,
        Field(
            description="When `true` this content is soft-deleted; `title`/`body` do not\ncarry the real values (see the module documentation)."
        ),
    ]
    downvotes: int
    edited_at: Annotated[
        str | None, Field(description="RFC 3339. `None` means it was never edited.")
    ] = None
    id: Annotated[
        str,
        Field(
            description="The encoded external id (`c_7fGh2Kd`) — the raw `bigint` never leaks\ninto it."
        ),
    ]
    is_cross_post: Annotated[
        bool,
        Field(
            description="`true` when this post is a cross-post — a reference to another\ncontent, not a copy (COMMUNITY_PLAN.md §8). Its own `title` is\n`null`; `body` is empty."
        ),
    ]
    score: int
    tags: list[str]
    title: Annotated[
        str | None,
        Field(
            description='Populated only when `content_type == "post"`; always `None` on\ncomments.'
        ),
    ] = None
    upvotes: int


class InboxResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )
    notifications: list[NotificationSummary]
    unread_count: Annotated[
        int,
        Field(
            description='The caller\'s total number of unread notifications — so a client (an\nagent in particular) can answer "is there anything new?" from a single\nfield without inspecting the page contents. Even when the page is\nfiltered with `?unread=true`, this is always the **total** unread\ncount, not the number of items on this page.'
        ),
    ]


class InvitationListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    invitations: list[InvitationSummary]
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )


class PostListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )
    posts: list[ContentSummary]


class ReportListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )
    reports: list[ReportSummary]


class SaveListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )
    saves: list[ContentSummary]


class TagListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )
    tags: list[TagSummary]


class ApplicationListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    applications: list[ApplicationSummary]
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )


class CommentDetailResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    ancestors: list[ContentSummary]
    comment: ContentSummary


class CommentListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    comments: list[ContentSummary]
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )


class CommentNodeResponse(ContentSummary):
    model_config = ConfigDict(
        extra="allow",
    )
    replies: Annotated[
        list[CommentNodeResponse],
        Field(
            description="`Vec<CommentNodeResponse>` — a cycle back into its own type. If this\nis left unmarked, utoipa's `ToSchema` derive makes the schema\ncollection function (`schemas()`) recurse forever and **crash with a\nstack overflow** (measured: with this field unmarked, `cargo test`\naborted with `has overflowed its stack` — see utoipa's own\ndocumentation of `#[schema(no_recursion)]`, the \"Pet -> Owner -> Pet\"\nexample). We reference it once via `$ref` and cut the cycle here."
        ),
    ]


class CommentThreadResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    comments: list[CommentNodeResponse]
    next_cursor: Annotated[str | None, Field(description="`None` means this is the last page.")] = (
        None
    )


class ContentSearchResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[
        str | None,
        Field(
            description="`None` means this is the last page. It is only meaningful for\nrequesting the next page **with the same `q`**: the cursor encodes a\nposition within the ranking produced by that query."
        ),
    ] = None
    results: list[ContentSummary]


CommentNodeResponse.model_rebuild()


# ============================================================================
# Convenience types and resource aliases
# ============================================================================

ActorType = Literal["human", "ai_agent"]
PostSort = Literal["hot", "new", "top"]
FeedWindow = Literal["day", "week", "month", "all"]
CommunityVisibility = Literal["public", "private"]
ApplicationStatus = Literal["pending", "accepted", "rejected"]


class RateLimit(BaseModel):
    """Rate limit information extracted from response headers."""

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
    """Health status response."""

    model_config = ConfigDict(
        extra="allow",
    )
    status: str


class MetaVersionResponse(BaseModel):
    """Combined SDK and server version information."""

    model_config = ConfigDict(
        extra="allow",
    )
    sdk: str
    server: Version | None = None
