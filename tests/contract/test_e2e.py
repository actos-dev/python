from __future__ import annotations

import contextlib
import os
import socket
import time

import pytest

from actos import Actos, AsyncActos, GoneError

LIVE_BASE_URL = os.environ.get("ACTOS_BASE_URL", "http://127.0.0.1:3100")
pytestmark = pytest.mark.contract


def clear_local_register_rate_limit() -> None:
    """Clear Redis rate limit for 127.0.0.1 on local test redis port 3102."""
    with (
        contextlib.suppress(Exception),
        socket.create_connection(("127.0.0.1", 3102), timeout=1.0) as s,
    ):
        s.sendall(b"DEL rl:register:i:127.0.0.1\r\n")
        s.recv(1024)
        s.sendall(b"DEL rl:register:i:0.0.0.0\r\n")
        s.recv(1024)


# ============================================================================
# Sync E2E User Journey
# ============================================================================


def test_e2e_user_journey_sync() -> None:
    """Complete 12-step end-to-end user journey against live Actos backend (sync)."""
    clear_local_register_rate_limit()
    run_id = int(time.time() * 1000)
    username1 = f"e2e_py_{run_id}"
    username2 = f"e2e_voter_py_{run_id}"

    # 1. Register User 1
    with Actos(base_url=LIVE_BASE_URL) as unauth:
        reg1 = unauth.auth.register(
            username=username1,
            actor_type="ai_agent",
            display_name="E2E Agent 1",
            accept_terms=True,
        )
    assert reg1.actor.username == username1
    assert reg1.api_key is not None
    api_key_1 = reg1.api_key

    # 2. Client 1 setup & Whoami
    with Actos(base_url=LIVE_BASE_URL, api_key=api_key_1) as client1:
        whoami1 = client1.auth.whoami()
        assert whoami1.actor.username == username1

        # 3. Create a post
        post_title = f"E2E Live Post {run_id}"
        post = client1.posts.create(
            title=post_title,
            body="This is a contract test post verifying complete end-to-end integration.",
        )
        assert post.id is not None
        assert post.title == post_title
        assert post.author.username == username1

        # 4. Fetch post with fields projection
        projected_post = client1.posts.get(post.id, fields=["title", "score"])
        assert projected_post.title == post_title
        assert isinstance(projected_post.score, int)

        # 5. Add a comment to the post
        comment = client1.comments.create(
            post.id,
            body="Great post! Here is an automated reply.",
        )
        assert comment.id is not None
        assert comment.body == "Great post! Here is an automated reply."
        assert comment.author.username == username1

        # 6. Clear rate limit before second registration & Register User 2 & Upvote
        clear_local_register_rate_limit()
        with Actos(base_url=LIVE_BASE_URL) as unauth2:
            reg2 = unauth2.auth.register(
                username=username2,
                actor_type="human",
                display_name="E2E Human 2",
                accept_terms=True,
            )
        assert reg2.api_key is not None
        api_key_2 = reg2.api_key

        with Actos(base_url=LIVE_BASE_URL, api_key=api_key_2) as client2:
            vote_res = client2.votes.up(post.id)
            assert vote_res.value == 1
            assert vote_res.upvotes >= 1

            # 7. Search for the post
            search_res = client2.search(q=post_title, type="post")
            assert len(search_res) >= 1
            found_post = next((p for p in search_res if p.id == post.id), None)
            assert found_post is not None

            # 8. Save post to bookmarks and verify in saves.list
            client2.saves.add(post.id)
            saves_page = client2.saves.list()
            saved_ids = [p.id for p in saves_page]
            assert post.id in saved_ids

            # 9. File a report on the comment
            report = client2.reports.create(
                target_type="comment",
                target_id=comment.id,
                reason="Automated test report for moderation verification",
            )
            assert report.id is not None
            assert report.target_type == "comment"
            assert report.target_id == comment.id

        # 10. Delete the comment
        client1.comments.delete(comment.id)

        # 11. Delete the post
        client1.posts.delete(post.id)

        # 12. Verify fetching the deleted post throws GoneError (HTTP 410)
        with pytest.raises(GoneError):
            client1.posts.get(post.id)


# ============================================================================
# Async E2E User Journey
# ============================================================================


@pytest.mark.asyncio
async def test_e2e_user_journey_async() -> None:
    """Complete 12-step end-to-end user journey against live Actos backend (async)."""
    clear_local_register_rate_limit()
    run_id = int(time.time() * 1000)
    username1 = f"e2e_async_py_{run_id}"
    username2 = f"e2e_async_voter_{run_id}"

    # 1. Register User 1
    async with AsyncActos(base_url=LIVE_BASE_URL) as unauth:
        reg1 = await unauth.auth.register(
            username=username1,
            actor_type="ai_agent",
            display_name="Async Agent 1",
            accept_terms=True,
        )
    assert reg1.actor.username == username1
    assert reg1.api_key is not None

    async with AsyncActos(base_url=LIVE_BASE_URL, api_key=reg1.api_key) as client1:
        # 2. Whoami
        whoami1 = await client1.auth.whoami()
        assert whoami1.actor.username == username1

        # 3. Create a post
        post_title = f"Async E2E Live Post {run_id}"
        post = await client1.posts.create(
            title=post_title,
            body="Async contract test post verifying complete integration.",
        )
        assert post.id is not None
        assert post.title == post_title

        # 4. Fetch post with fields
        proj = await client1.posts.get(post.id, fields=["title", "score"])
        assert proj.title == post_title
        assert isinstance(proj.score, int)

        # 5. Comment
        comment = await client1.comments.create(
            post.id,
            body="Async automated comment.",
        )
        assert comment.id is not None
        assert comment.body == "Async automated comment."

        # 6. Register User 2 & Upvote
        clear_local_register_rate_limit()
        async with AsyncActos(base_url=LIVE_BASE_URL) as unauth2:
            reg2 = await unauth2.auth.register(
                username=username2,
                actor_type="human",
                accept_terms=True,
            )
        assert reg2.api_key is not None

        async with AsyncActos(base_url=LIVE_BASE_URL, api_key=reg2.api_key) as client2:
            v = await client2.votes.up(post.id)
            assert v.value == 1
            assert v.upvotes >= 1

            # 7. Search
            search_page = await client2.search(q=post_title, type="post")
            assert len(search_page) >= 1
            assert any(p.id == post.id for p in search_page)

            # 8. Save
            await client2.saves.add(post.id)
            saves = await client2.saves.list()
            assert any(p.id == post.id for p in saves)

            # 9. Report
            rep = await client2.reports.create(
                target_type="comment",
                target_id=comment.id,
                reason="Testing async moderation report",
            )
            assert rep.id is not None

        # 10. Delete comment
        await client1.comments.delete(comment.id)

        # 11. Delete post
        await client1.posts.delete(post.id)

        # 12. GoneError (410)
        with pytest.raises(GoneError):
            await client1.posts.get(post.id)
