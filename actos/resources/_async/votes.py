"""Votes resource for Actos API."""

from __future__ import annotations

from actos.resources._async.base import BaseResource


class VotesResource(BaseResource):
    """Handles upvoting and downvoting of posts and comments."""
