from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from course_manager.errors import CourseManagerError, ErrorCode
from course_manager.storage import RequestResult, Storage


@pytest.mark.asyncio
async def test_duplicate_request_is_idempotent_and_threshold_votes_are_distinct(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        await storage.set_current_term("1" * 18, "2027-spring")
        first = await storage.record_request(
            guild_id="1" * 18,
            user_id="2" * 18,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            term="2027-spring",
            daily_limit=3,
            kind="new",
        )
        duplicate = await storage.record_request(
            guild_id="1" * 18,
            user_id="2" * 18,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            term="2027-spring",
            daily_limit=3,
            kind="new",
        )
        second = await storage.record_request(
            guild_id="1" * 18,
            user_id="3" * 18,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            term="2027-spring",
            daily_limit=3,
            kind="new",
        )
        assert first.charged is True
        assert duplicate.charged is False
        assert duplicate.request_id == first.request_id
        assert set(second.requester_ids) == {"2" * 18, "3" * 18}


@pytest.mark.asyncio
async def test_daily_request_limit_is_durable(tmp_path: Path) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        user_id = "2" * 18
        await storage.set_current_term(guild_id, "2027-spring")
        for course_number in range(2):
            await storage.record_request(
                guild_id=guild_id,
                user_id=user_id,
                code=f"100.00{course_number}",
                title="Course",
                program="Other",
                term="2027-spring",
                daily_limit=2,
                kind="new",
            )
        with pytest.raises(CourseManagerError) as error:
            await storage.record_request(
                guild_id=guild_id,
                user_id=user_id,
                code="100.002",
                title="Course",
                program="Other",
                term="2027-spring",
                daily_limit=2,
                kind="new",
            )
        assert error.value.code is ErrorCode.QUOTA_EXCEEDED


@pytest.mark.asyncio
async def test_active_course_term_interest_is_idempotent(tmp_path: Path) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        await storage.set_current_term(guild_id, "2027-spring")
        await storage.adopt_course(
            guild_id=guild_id,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            channel_id="9" * 18,
            term="2027-spring",
            actor_id="2" * 18,
            status="active",
            reason="manual pilot adoption",
        )
        await storage.associate_course_term(
            guild_id=guild_id,
            code="535.641",
            term="2027-spring",
            actor_id="3" * 18,
        )
        async with storage._db().execute(
            """
            SELECT COUNT(*) AS count FROM course_terms
            WHERE guild_id = ? AND code = ? AND term = ?
            """,
            (guild_id, "535.641", "2027-spring"),
        ) as cursor:
            row = await cursor.fetchone()
        assert row is not None
        assert int(row["count"]) == 1


@pytest.mark.asyncio
async def test_unlisted_course_review_approves_or_rejects_pending_demand(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        term = "2027-spring"
        code = "999.999"
        await storage.set_current_term(guild_id, term)
        for user_id in ("2" * 18, "3" * 18):
            await storage.record_request(
                guild_id=guild_id,
                user_id=user_id,
                code=code,
                title="Newly Offered Systems Course",
                program="Other",
                term=term,
                daily_limit=3,
                kind="new",
            )

        review = await storage.review_unlisted_course(
            guild_id=guild_id,
            code=code,
            term=term,
            decision="approved",
            title="Newly Offered Systems Course",
            program="Systems Engineering",
            source_url="https://ep.jhu.edu/courses/",
            actor_id="4" * 18,
            reason="Verified by SIS for Spring 2027",
        )
        approved = await storage.approved_catalog_reviews(guild_id)
        assert review.decision == "approved"
        assert [(item.code, item.title) for item in approved] == [
            (code, "Newly Offered Systems Course")
        ]

        await storage.review_unlisted_course(
            guild_id=guild_id,
            code=code,
            term=term,
            decision="rejected",
            title=review.title,
            program=review.program,
            source_url=review.source_url,
            actor_id="4" * 18,
            reason="Not offered in the verified current term",
        )
        assert await storage.pending_requester_ids(guild_id, code, term) == ()
        assert await storage.catalog_review(guild_id, code, term) is not None


@pytest.mark.asyncio
async def test_catalog_review_retention_preserves_approval_but_removes_actor(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        term = "2027-spring"
        code = "999.999"
        await storage.set_current_term(guild_id, term)
        await storage.record_request(
            guild_id=guild_id,
            user_id="2" * 18,
            code=code,
            title="Newly Offered Systems Course",
            program="Other",
            term=term,
            daily_limit=3,
            kind="new",
        )
        await storage.review_unlisted_course(
            guild_id=guild_id,
            code=code,
            term=term,
            decision="approved",
            title="Newly Offered Systems Course",
            program="Systems Engineering",
            source_url="https://ep.jhu.edu/courses/",
            actor_id="4" * 18,
            reason="Verified in the public course directory",
        )
        old = (
            (datetime.now(UTC) - timedelta(days=181))
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
        await storage._db().execute(
            """
            UPDATE course_catalog_reviews
            SET created_at = ?, updated_at = ?
            WHERE guild_id = ? AND code = ? AND term = ?
            """,
            (old, old, guild_id, code, term),
        )
        await storage._db().commit()

        await storage.apply_retention()

        review = await storage.catalog_review(guild_id, code, term)
        assert review is not None
        assert review.reviewed_by is None
        assert review.decision == "approved"


@pytest.mark.asyncio
async def test_moderator_can_set_and_clear_exceptional_course_policy(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        term = "2027-spring"
        await storage.set_current_term(guild_id, term)
        await storage.adopt_course(
            guild_id=guild_id,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            channel_id="9" * 18,
            term=term,
            actor_id="2" * 18,
            status="active",
            reason="scheduler fixture",
        )
        await storage.set_course_policy(
            guild_id=guild_id,
            code="535.641",
            policy="hold",
            actor_id="3" * 18,
            reason="review an access exception",
        )
        managed = await storage.managed_courses_for_term(guild_id, term)
        assert managed[0].held is True
        assert managed[0].kept is False

        await storage.set_course_policy(
            guild_id=guild_id,
            code="535.641",
            policy="clear",
            actor_id="3" * 18,
            reason="exception resolved",
        )
        managed = await storage.managed_courses_for_term(guild_id, term)
        assert managed[0].held is False
        assert managed[0].kept is False


@pytest.mark.asyncio
async def test_term_close_evaluates_active_courses_even_without_current_term_interest(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        await storage.set_current_term(guild_id, "2027-spring")
        await storage.set_current_term(guild_id, "2027-summer")
        await storage.adopt_course(
            guild_id=guild_id,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            channel_id="9" * 18,
            term="2027-summer",
            actor_id="2" * 18,
            status="active",
            reason="future-term adoption",
        )

        managed = await storage.managed_courses_for_term(guild_id, "2027-spring")

        assert [(course.code, course.terms) for course in managed] == [
            ("535.641", frozenset({"2027-summer"}))
        ]


@pytest.mark.asyncio
async def test_concurrent_requests_share_one_safe_writer(tmp_path: Path) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        await storage.set_current_term(guild_id, "2027-spring")

        async def request(user_id: str) -> RequestResult:
            return await storage.record_request(
                guild_id=guild_id,
                user_id=user_id,
                code="535.641",
                title="Mathematical Methods",
                program="Applied and Computational Mathematics",
                term="2027-spring",
                daily_limit=3,
                kind="new",
            )

        first, second = await asyncio.gather(request("2" * 18), request("3" * 18))
        assert first.charged and second.charged
        assert len(set(first.requester_ids) | set(second.requester_ids)) == 2


@pytest.mark.asyncio
async def test_failed_notice_claim_is_retryable_but_success_is_not_duplicated(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        claim = await storage.claim_operation(
            "1" * 18,
            "535.641",
            "course.request.fulfill",
            "threshold reached",
            "course-request:535.641:2027-spring:new",
        )
        retry = await storage.claim_operation(
            "1" * 18,
            "535.641",
            "course.request.fulfill",
            "threshold reached",
            "course-request:535.641:2027-spring:new",
        )
        assert claim.should_send is True
        assert retry.should_send is False
        await storage.finish_operation(claim.id, succeeded=False, detail="queue failed")
        repaired = await storage.claim_operation(
            "1" * 18,
            "535.641",
            "course.request.fulfill",
            "threshold reached",
            "course-request:535.641:2027-spring:new",
        )
        assert repaired.should_send is True
        await storage.finish_operation(repaired.id, succeeded=True, external_id="9" * 18)
        completed = await storage.claim_operation(
            "1" * 18,
            "535.641",
            "course.request.fulfill",
            "threshold reached",
            "course-request:535.641:2027-spring:new",
        )
        assert completed.should_send is False


@pytest.mark.asyncio
async def test_retention_preserves_unresolved_operations(tmp_path: Path) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        old = (
            (datetime.now(UTC) - timedelta(days=181))
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
        await storage._db().execute(
            """
            INSERT INTO operations (
                id, idempotency_key, guild_id, code, action, state, external_id, detail,
                created_at, updated_at
            ) VALUES ('resolved', 'test:resolved', ?, NULL, 'notice', 'succeeded',
                      NULL, NULL, ?, ?),
                     ('repair', 'test:repair', ?, NULL, 'create', 'needs_repair',
                      NULL, NULL, ?, ?)
            """,
            (guild_id, old, old, guild_id, old, old),
        )
        await storage._db().commit()
        await storage.apply_retention()
        assert await storage.operation("resolved") is None
        assert await storage.operation("repair") is not None


@pytest.mark.asyncio
async def test_adoption_resolves_pending_requests_for_retention(tmp_path: Path) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        term = "2027-spring"
        await storage.set_current_term(guild_id, term)
        await storage.record_request(
            guild_id=guild_id,
            user_id="2" * 18,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            term=term,
            daily_limit=3,
            kind="new",
        )
        await storage.adopt_course(
            guild_id=guild_id,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            channel_id="9" * 18,
            term=term,
            actor_id="3" * 18,
            status="active",
            reason="manual approval",
        )
        async with storage._db().execute(
            "SELECT status FROM requests WHERE guild_id = ? AND code = ?",
            (guild_id, "535.641"),
        ) as cursor:
            row = await cursor.fetchone()
        assert row is not None
        assert row["status"] == "fulfilled"


@pytest.mark.asyncio
async def test_due_term_remains_retryable_while_closing(tmp_path: Path) -> None:
    async with Storage(tmp_path / "test.sqlite") as storage:
        guild_id = "1" * 18
        await storage.set_current_term(guild_id, "2027-spring", ends_at=date(2027, 5, 4))
        assert await storage.due_terms(guild_id, date(2027, 5, 4)) == ["2027-spring"]
        await storage.set_term_state(guild_id, "2027-spring", "closing")
        assert await storage.due_terms(guild_id, date(2027, 5, 5)) == ["2027-spring"]
        await storage.set_term_state(guild_id, "2027-spring", "closed")
        assert await storage.due_terms(guild_id, date(2027, 5, 6)) == []
