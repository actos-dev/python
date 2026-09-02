"""Official Python SDK for the Actos platform (sync + async)."""

from __future__ import annotations

from actos import errors, types
from actos._pagination import Page
from actos.client import Actos, AsyncActos
from actos.errors import (
    ActosAPIError,
    ActosError,
    ActosTransportError,
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BannedError,
    ConflictError,
    ForbiddenError,
    GoneError,
    InternalServerError,
    InvalidCursorError,
    InvalidKeyError,
    NotFoundError,
    RateLimitError,
    UnsupportedMediaError,
    ValidationError,
    create_api_error,
)
from actos.types import (
    Actor,
    ActorProfile,
    Comment,
    CommentDetail,
    CommentNode,
    CommentSummary,
    ErrorCode,
    FeedWindow,
    Post,
    PostSort,
    RateLimit,
    Tag,
)

__version__ = "0.1.0"

__all__ = [
    "APIConnectionError",
    "APITimeoutError",
    "Actor",
    "ActorProfile",
    "Actos",
    "ActosAPIError",
    "ActosError",
    "ActosTransportError",
    "AsyncActos",
    "AuthenticationError",
    "BannedError",
    "Comment",
    "CommentDetail",
    "CommentNode",
    "CommentSummary",
    "ConflictError",
    "ErrorCode",
    "FeedWindow",
    "ForbiddenError",
    "GoneError",
    "InternalServerError",
    "InvalidCursorError",
    "InvalidKeyError",
    "NotFoundError",
    "Page",
    "Post",
    "PostSort",
    "RateLimit",
    "RateLimitError",
    "Tag",
    "UnsupportedMediaError",
    "ValidationError",
    "__version__",
    "create_api_error",
    "errors",
    "types",
]
