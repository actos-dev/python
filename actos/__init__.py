"""Official Python SDK for the Actos platform (sync + async)."""

from __future__ import annotations

from actos import errors, types
from actos.errors import (
    ActosAPIError,
    ActosError,
    ActosTransportError,
    APIConnectionError,
    APITimeoutError,
)
from actos.types import (
    Actor,
    ActorProfile,
    Comment,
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
    "ActosAPIError",
    "ActosError",
    "ActosTransportError",
    "Comment",
    "CommentSummary",
    "ErrorCode",
    "FeedWindow",
    "Post",
    "PostSort",
    "RateLimit",
    "Tag",
    "__version__",
    "errors",
    "types",
]
