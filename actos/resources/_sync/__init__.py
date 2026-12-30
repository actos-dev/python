# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Async resources for Actos Python SDK."""

from __future__ import annotations

from actos.resources._sync.actors import ActorsResource
from actos.resources._sync.admin import AdminResource
from actos.resources._sync.auth import AuthResource
from actos.resources._sync.comments import CommentsResource
from actos.resources._sync.communities import CommunitiesResource, InvitationsResource
from actos.resources._sync.feed import FeedResource
from actos.resources._sync.inbox import InboxResource
from actos.resources._sync.legal import LegalResource
from actos.resources._sync.meta import MetaResource
from actos.resources._sync.posts import PostsResource
from actos.resources._sync.reports import ReportsResource
from actos.resources._sync.saves import SavesResource
from actos.resources._sync.search import SearchResource
from actos.resources._sync.tags import TagsResource
from actos.resources._sync.votes import VotesResource

__all__ = [
    "ActorsResource",
    "AdminResource",
    "AuthResource",
    "CommentsResource",
    "CommunitiesResource",
    "FeedResource",
    "InboxResource",
    "InvitationsResource",
    "LegalResource",
    "MetaResource",
    "PostsResource",
    "ReportsResource",
    "SavesResource",
    "SearchResource",
    "TagsResource",
    "VotesResource",
]
