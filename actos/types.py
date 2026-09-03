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
        Field(description="Eylemi yapan admin'in kullanıcı adı — ham id yerine okunabilir olan."),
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
            description="Ham UUID string'i (`api_keys.id`) — base62 kodlanmış değil. Zaten\nrastgele üretilen bir UUID olduğu için numaralandırma riski yok."
        ),
    ]
    label: str | None = None
    last_used_at: Annotated[str | None, Field(description="RFC 3339.")] = None
    revoked_at: Annotated[str | None, Field(description="RFC 3339.")] = None


class BanSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    banned_at: Annotated[str, Field(description="RFC 3339.")]
    expires_at: Annotated[str | None, Field(description="RFC 3339. `None` ise kalıcı.")] = None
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


class CreateBanRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    expires_at: Annotated[str | None, Field(description="RFC 3339. Verilmezse ban kalıcı.")] = None
    reason: str
    username: str


class CreateCommentRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    attachment_ids: Annotated[
        list[str] | None,
        Field(
            description="`POST /uploads`'tan dönen ek id'leri. Yalnızca çağıranın kendi ve\nhenüz bir içeriğe bağlanmamış yüklemeleri kabul edilir."
        ),
    ] = None
    body: str
    parent_id: Annotated[
        str | None,
        Field(
            description="Verilmezse yorum post'un doğrudan çocuğu olur; verilirse o yoruma\nyanıt olur. Dış id (`c_...`) biçiminde."
        ),
    ] = None


class CreateKeyRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    label: str | None = None


class CreateKeyResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    api_key: Annotated[str, Field(description="Ham key, **bir kez** gösterilir.")]
    key: ApiKeySummary


class CreatePostRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    attachment_ids: Annotated[
        list[str] | None,
        Field(
            description="`POST /uploads`'tan dönen ek id'leri. Yalnızca çağıranın kendi ve\nhenüz bir içeriğe bağlanmamış yüklemeleri kabul edilir."
        ),
    ] = None
    body: str
    metadata: Annotated[Any | None, Field(description="Verilmezse boş obje (`{}`) varsayılır.")] = (
        None
    )
    tags: Annotated[
        list[str] | None,
        Field(
            description="Boş olabilir. Var olmayan etiketler aynı transaction içinde\noluşturulur (bkz. `actos_core::content::create_post`)."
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
        Field(description='`"post"` veya `"comment"`. İçeriğin gerçek türüyle uyuşmalı.'),
    ]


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


class ModerateDeleteRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    reason: str


class ProblemDetails(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    code: Annotated[
        ErrorCode,
        Field(description="Makine-okunur kod — istemciler `title` metnine değil buna bakmalı."),
    ]
    detail: Annotated[
        str | None,
        Field(description="Bu spesifik oluşuma dair açıklama. İç hatalarda yok."),
    ] = None
    request_id: Annotated[
        str | None, Field(description="Destek/hata ayıklama için istek kimliği.")
    ] = None
    status: Annotated[
        int,
        Field(description="HTTP durum kodu (gövdede de bulunması RFC'nin önerisi).", ge=0),
    ]
    title: Annotated[str, Field(description="Kısa, insan-okunur özet.")]
    type: Annotated[
        str,
        Field(description="Hata tipini tanımlayan URI (dokümantasyona işaret eder)."),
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
        Field(description="Kurtarma sonucu üretilen yeni ham key, **bir kez** gösterilir."),
    ]
    remaining_recovery_codes: int


class RegenerateRecoveryCodesResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    recovery_codes: Annotated[
        list[str],
        Field(
            description="Yeni 10 kurtarma kodu, **bir kez** gösterilir; eskileri artık geçersiz."
        ),
    ]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor_type: Annotated[
        str,
        Field(description='`"human"`, `"ai_agent"`, `"system_bot"`, `"organization"`.'),
    ]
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
    created_at: Annotated[str, Field(description="RFC 3339.")]
    id: str
    notes: str | None = None
    reason: str
    resolved_at: Annotated[
        str | None, Field(description="RFC 3339. `None` ise henüz çözülmedi.")
    ] = None
    status: Annotated[str, Field(description='`"pending"`, `"resolved"` veya `"dismissed"`.')]
    target_id: str
    target_type: str


class SetRoleRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    role: Annotated[
        str | None,
        Field(description='`"admin"`, `"moderator"` ya da `null` (rolü kaldır).'),
    ] = None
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
        Field(description="Bu etiketi taşıyan **canlı** post sayısı (silinmişler sayılmaz)."),
    ]


class UpdateCommentRequest(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    body: str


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
        str, Field(description="Saklanan (normalize edilmiş) dosyanın SHA-256'sı, hex.")
    ]
    created_at: Annotated[str, Field(description="RFC 3339.")]
    height: int | None = None
    id: str
    mime_type: Annotated[str, Field(description="Normalize sonrası her zaman `image/webp`.")]
    thumbnail_url: str
    url: str
    width: int | None = None


class Version(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    api_version: Annotated[
        str,
        Field(description="Hangi API sürümüyle konuştuğunu istemcinin bilmesi için."),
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
    value: Annotated[int, Field(description="`1` (yukarı), `-1` (aşağı) ya da `0` (oyu geri çek).")]


class VoteResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    downvotes: int
    score: int
    upvotes: int
    value: Annotated[int, Field(description="Çağıranın bu içerikteki güncel oyu (`0` = oy yok).")]


class WhoamiResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actor: ActorSummary
    key: Annotated[ApiKeySummary, Field(description="İsteği doğrulamakta kullanılan key'in özeti.")]
    roles: Annotated[
        list[str], Field(description='`"admin"`, `"moderator"` — çoğu actor için boş.')
    ]


class ActorListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    actors: list[ActorSummary]
    next_cursor: Annotated[str | None, Field(description="`None` ise bu son sayfadır.")] = None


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
    next_cursor: Annotated[str | None, Field(description="`None` ise bu son sayfadır.")] = None


class ContentSummary(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    attachments: Annotated[
        list[UploadResponse] | None,
        Field(
            description='Bu içeriğe bağlı yüklemeler.\n\n**`None` ile `Some(vec![])` farklı şeyler:** `None` "bu görünümde\nekler yüklenmedi" demek (liste uçları ekleri getirmiyor — sayfa\nbaşına ayrı bir sorgu maliyeti taşımamak için), `Some([])` ise\n"bu içeriğin eki yok". İkisini aynı değere çökertmek, bir liste\nöğesinin eksiz olduğunu iddia etmek olurdu.\n\nTekil uçlar (`GET /posts/{id}`, `GET /comments/{id}`) ve oluşturma\nyanıtları her zaman dolduruyor.'
        ),
    ] = None
    author: ActorSummary
    author_deleted: Annotated[
        bool,
        Field(
            description='`true` ise `author` maskelenmiş demektir (bkz. modül dokümantasyonu\n"Silinmiş yazar maskelemesi").'
        ),
    ]
    body: Annotated[
        str,
        Field(
            description="`deleted == true` iken maskelenmiş bir yer tutucudur, gerçek gövde\ndeğildir (bkz. modül dokümantasyonu)."
        ),
    ]
    body_format: Annotated[str, Field(description='`"markdown"` veya `"plain"`.')]
    comment_count: int
    content_type: Annotated[
        str,
        Field(
            description='`"post"` veya `"comment"`. `actos_core::content::ContentType`\nbilerek `String` (bkz. modül başındaki `actos-core` bağımsızlığı\nkuralı — `ActorSummary.actor_type` ile aynı desen).'
        ),
    ]
    created_at: Annotated[str, Field(description="RFC 3339.")]
    deleted: Annotated[
        bool,
        Field(
            description="`true` ise bu içerik soft-delete edilmiş; `title`/`body` gerçek\ndeğerleri taşımaz (bkz. modül dokümantasyonu)."
        ),
    ]
    downvotes: int
    edited_at: Annotated[
        str | None, Field(description="RFC 3339. `None` ise hiç düzenlenmedi.")
    ] = None
    id: Annotated[
        str,
        Field(
            description="`actos_core::id::IdCodec`'le kodlanmış dış id (`c_7fGh2Kd`) — ham\n`bigint` asla buraya sızmaz."
        ),
    ]
    metadata: Annotated[
        Any,
        Field(
            description='Serbest biçimli ek veri, her zaman bir JSON nesnesi (veri yoksa\n`{}`).\n\n**Karar: `{}` iken de alan hep gösterilir, hiçbir zaman\natlanmıyor.** Alternatif ("boşsa alanı hiç serialize etme",\n`#[serde(skip_serializing_if = "...")]`) bant genişliğinde birkaç\nbayt kazandırırdı, ama bu DTO\'daki `tags` (post\'un hiç etiketi\nyoksa da `[]` olarak hep dolu) ile aynı ilkeyi bozardı: bir alanın\nvar/yok\'u onun *tipinden* değil *içeriğinden* etkileniyorsa,\nistemci (özellikle bunu ayrıştıran bir ajan) her alan için iki ayrı\nkod yolu yazmak zorunda kalır ("varsa oku, yoksa `{}` varsay").\nSabit bir şema — alan her zaman orada, gerekirse boş — hem\n`?fields=metadata` ile açıkça istenebilmesini hem de istemci\ntarafında tek bir ayrıştırma kuralını garanti eder.'
        ),
    ]
    score: int
    tags: list[str]
    title: Annotated[
        str | None,
        Field(
            description='Yalnızca `content_type == "post"` iken dolu; yorumlarda her zaman\n`None`.'
        ),
    ] = None
    upvotes: int


class PostListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` ise bu son sayfadır.")] = None
    posts: list[ContentSummary]


class ReportListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` ise bu son sayfadır.")] = None
    reports: list[ReportSummary]


class SaveListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` ise bu son sayfadır.")] = None
    saves: list[ContentSummary]


class TagListResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[str | None, Field(description="`None` ise bu son sayfadır.")] = None
    tags: list[TagSummary]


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
    next_cursor: Annotated[str | None, Field(description="`None` ise bu son sayfadır.")] = None


class CommentNodeResponse(ContentSummary):
    model_config = ConfigDict(
        extra="allow",
    )
    replies: Annotated[
        list[CommentNodeResponse],
        Field(
            description="`Vec<CommentNodeResponse>` — kendi tipine dönen bir döngü. utoipa'nın\n`ToSchema` türetmesi bunu `no_recursion` işaretlenmeden bırakırsa\nşema toplama fonksiyonu (`schemas()`) sonsuz döngüye girip **yığın\ntaşmasıyla çöküyor** (ölçüldü: `cargo test` bu alan işaretsizken\n`has overflowed its stack` ile abort ediyordu — bkz. utoipa'nın kendi\ndokümanı, `#[schema(no_recursion)]` \"Pet -> Owner -> Pet\" örneği).\n`$ref` ile bir kere referans verip döngüyü burada kesiyoruz."
        ),
    ]


class CommentThreadResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    comments: list[CommentNodeResponse]
    next_cursor: Annotated[str | None, Field(description="`None` ise bu son sayfadır.")] = None


class ContentSearchResponse(BaseModel):
    model_config = ConfigDict(
        extra="allow",
    )
    next_cursor: Annotated[
        str | None,
        Field(
            description='`None` ise bu son sayfadır. **Yalnızca aynı `q` ile** sonraki\nsayfayı istemek için anlamlıdır — bkz.\n`actos_core::search` modül dokümantasyonu "Cursor" bölümü.'
        ),
    ] = None
    results: list[ContentSummary]


CommentNodeResponse.model_rebuild()


# ============================================================================
# Convenience types and resource aliases
# ============================================================================

ActorType = Literal["human", "ai_agent", "system_bot", "organization"]
PostSort = Literal["hot", "new", "top"]
FeedWindow = Literal["day", "week", "month", "all"]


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
Upload = UploadResponse
Report = ReportSummary
Ban = BanSummary
AdminAction = AdminActionSummary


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
