"""Durable SQLite metadata storage."""

from __future__ import annotations

import asyncio
import sqlite3
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import wraps
from pathlib import Path
from typing import Concatenate, Final, cast

import aiosqlite

from .errors import CourseManagerError, ErrorCode


def serialized_write[**P, R](
    method: Callable[Concatenate[Storage, P], Awaitable[R]],
) -> Callable[Concatenate[Storage, P], Awaitable[R]]:
    """Serialize complete database transactions on the single bot connection."""

    @wraps(method)
    async def wrapper(self: Storage, *args: P.args, **kwargs: P.kwargs) -> R:
        async with self._write_lock:
            return await method(self, *args, **kwargs)

    return cast(Callable[Concatenate["Storage", P], Awaitable[R]], wrapper)


SCHEMA: Final = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS terms (
    guild_id TEXT NOT NULL,
    name TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('open', 'closing', 'closed')),
    is_current INTEGER NOT NULL DEFAULT 0 CHECK (is_current IN (0, 1)),
    ends_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (guild_id, name)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_current_term_per_guild
ON terms (guild_id) WHERE is_current = 1;

CREATE TABLE IF NOT EXISTS courses (
    guild_id TEXT NOT NULL,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    program TEXT NOT NULL,
    channel_id TEXT,
    status TEXT NOT NULL CHECK (
        status IN ('requested', 'active', 'archived', 'needs_repair')
    ),
    keep INTEGER NOT NULL DEFAULT 0 CHECK (keep IN (0, 1)),
    moderation_hold INTEGER NOT NULL DEFAULT 0 CHECK (moderation_hold IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (guild_id, code),
    UNIQUE (guild_id, channel_id),
    CHECK (status NOT IN ('active', 'archived') OR channel_id IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS requests (
    id TEXT NOT NULL PRIMARY KEY,
    guild_id TEXT NOT NULL,
    code TEXT NOT NULL,
    term TEXT NOT NULL,
    user_id TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('new', 'restore')),
    status TEXT NOT NULL CHECK (status IN ('pending', 'fulfilled', 'rejected')),
    day_key TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (guild_id, code) REFERENCES courses (guild_id, code),
    FOREIGN KEY (guild_id, term) REFERENCES terms (guild_id, name),
    UNIQUE (guild_id, code, term, user_id, kind)
);

CREATE TABLE IF NOT EXISTS course_terms (
    guild_id TEXT NOT NULL,
    code TEXT NOT NULL,
    term TEXT NOT NULL,
    added_at TEXT NOT NULL,
    actor_id TEXT,
    PRIMARY KEY (guild_id, code, term),
    FOREIGN KEY (guild_id, code) REFERENCES courses (guild_id, code),
    FOREIGN KEY (guild_id, term) REFERENCES terms (guild_id, name)
);

CREATE TABLE IF NOT EXISTS course_catalog_reviews (
    guild_id TEXT NOT NULL,
    code TEXT NOT NULL,
    term TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')),
    title TEXT NOT NULL,
    program TEXT NOT NULL,
    source_url TEXT NOT NULL,
    reviewed_by TEXT,
    reason TEXT NOT NULL,
    verified_on TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (guild_id, code, term),
    FOREIGN KEY (guild_id, code) REFERENCES courses (guild_id, code),
    FOREIGN KEY (guild_id, term) REFERENCES terms (guild_id, name)
);

CREATE TABLE IF NOT EXISTS operations (
    id TEXT NOT NULL PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    guild_id TEXT NOT NULL,
    code TEXT,
    action TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('intent', 'succeeded', 'needs_repair')),
    external_id TEXT,
    detail TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit (
    id TEXT NOT NULL PRIMARY KEY,
    guild_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    code TEXT,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def utc_now() -> str:
    """Return an ISO 8601 UTC timestamp."""
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True, slots=True)
class CourseRecord:
    code: str
    title: str
    program: str
    channel_id: str | None
    status: str


@dataclass(frozen=True, slots=True)
class RequestResult:
    request_id: str
    charged: bool
    requester_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class OperationClaim:
    id: str
    state: str
    should_send: bool


@dataclass(frozen=True, slots=True)
class ManagedCourse:
    code: str
    title: str
    program: str
    channel_id: str | None
    status: str
    terms: frozenset[str]
    kept: bool
    held: bool
    needs_repair: bool


@dataclass(frozen=True, slots=True)
class CatalogReview:
    code: str
    term: str
    decision: str
    title: str
    program: str
    source_url: str
    reviewed_by: str | None
    reason: str
    verified_on: str


class Storage:
    """Single-writer SQLite repository for one deployed bot."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.connection: aiosqlite.Connection | None = None
        self._write_lock = asyncio.Lock()

    async def __aenter__(self) -> Storage:
        await self.open()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    async def open(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = await aiosqlite.connect(self.path)
        connection.row_factory = aiosqlite.Row
        await connection.execute("PRAGMA foreign_keys = ON")
        await connection.execute("PRAGMA journal_mode = WAL")
        await connection.execute("PRAGMA busy_timeout = 5000")
        await connection.executescript(SCHEMA)
        async with connection.execute("PRAGMA table_info(operations)") as cursor:
            operation_columns = {str(row["name"]) async for row in cursor}
        if "idempotency_key" not in operation_columns:
            await connection.execute("ALTER TABLE operations ADD COLUMN idempotency_key TEXT")
        await connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS operation_idempotency_key_unique
            ON operations(idempotency_key)
            WHERE idempotency_key IS NOT NULL
            """
        )
        async with connection.execute("PRAGMA table_info(terms)") as cursor:
            term_columns = {str(row["name"]) async for row in cursor}
        if "ends_at" not in term_columns:
            await connection.execute("ALTER TABLE terms ADD COLUMN ends_at TEXT")
        await connection.commit()
        self.connection = connection

    async def close(self) -> None:
        if self.connection is not None:
            await self.connection.close()
            self.connection = None

    def _db(self) -> aiosqlite.Connection:
        if self.connection is None:
            raise RuntimeError("storage is not open")
        return self.connection

    @serialized_write
    async def set_current_term(self, guild_id: str, term: str, ends_at: date | None = None) -> None:
        now = utc_now()
        db = self._db()
        async with db.execute(
            "SELECT state FROM terms WHERE guild_id = ? AND name = ?",
            (guild_id, term),
        ) as cursor:
            row = await cursor.fetchone()
        if row is not None and row["state"] != "open":
            raise CourseManagerError(ErrorCode.TERM_NOT_OPEN, "term is not open")
        await db.execute("BEGIN IMMEDIATE")
        try:
            await db.execute(
                "UPDATE terms SET is_current = 0, updated_at = ? "
                "WHERE guild_id = ? AND is_current = 1",
                (now, guild_id),
            )
            await db.execute(
                """
                INSERT INTO terms (
                    guild_id, name, state, is_current, ends_at, created_at, updated_at
                ) VALUES (?, ?, 'open', 1, ?, ?, ?)
                ON CONFLICT(guild_id, name) DO UPDATE SET
                    state = 'open',
                    is_current = 1,
                    ends_at = excluded.ends_at,
                    updated_at = excluded.updated_at
                """,
                (
                    guild_id,
                    term,
                    None if ends_at is None else ends_at.isoformat(),
                    now,
                    now,
                ),
            )
            await db.commit()
        except Exception:
            await db.rollback()
            raise

    async def current_term(self, guild_id: str) -> str:
        async with self._db().execute(
            """
            SELECT name FROM terms
            WHERE guild_id = ? AND is_current = 1 AND state = 'open'
            """,
            (guild_id,),
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            raise CourseManagerError(
                ErrorCode.TERM_NOT_OPEN,
                "A moderator must set the current open term first.",
            )
        return str(row["name"])

    async def due_terms(self, guild_id: str, now: date) -> list[str]:
        """Return open/closing terms whose configured close date has arrived."""
        async with self._db().execute(
            """
            SELECT name FROM terms
            WHERE guild_id = ? AND state IN ('open', 'closing')
              AND ends_at IS NOT NULL AND date(ends_at) <= date(?)
            ORDER BY ends_at, name
            """,
            (guild_id, now.isoformat()),
        ) as cursor:
            rows = await cursor.fetchall()
        return [str(row["name"]) for row in rows]

    @serialized_write
    async def set_term_state(self, guild_id: str, term: str, state: str) -> None:
        if state not in {"open", "closing", "closed"}:
            raise CourseManagerError(ErrorCode.UNSUPPORTED, "unsupported term state")
        cursor = await self._db().execute(
            """
            UPDATE terms SET state = ?, updated_at = ?
            WHERE guild_id = ? AND name = ?
            """,
            (state, utc_now(), guild_id, term),
        )
        if cursor.rowcount == 0:
            raise CourseManagerError(ErrorCode.TERM_NOT_OPEN, "term was not found")
        await self._db().commit()

    async def get_course(self, guild_id: str, code: str) -> CourseRecord | None:
        async with self._db().execute(
            """
            SELECT code, title, program, channel_id, status
            FROM courses WHERE guild_id = ? AND code = ?
            """,
            (guild_id, code),
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None
        return CourseRecord(
            code=str(row["code"]),
            title=str(row["title"]),
            program=str(row["program"]),
            channel_id=None if row["channel_id"] is None else str(row["channel_id"]),
            status=str(row["status"]),
        )

    async def catalog_review(self, guild_id: str, code: str, term: str) -> CatalogReview | None:
        async with self._db().execute(
            """
            SELECT code, term, decision, title, program, source_url,
                   reviewed_by, reason, verified_on
            FROM course_catalog_reviews
            WHERE guild_id = ? AND code = ? AND term = ?
            """,
            (guild_id, code, term),
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None
        return CatalogReview(
            code=str(row["code"]),
            term=str(row["term"]),
            decision=str(row["decision"]),
            title=str(row["title"]),
            program=str(row["program"]),
            source_url=str(row["source_url"]),
            reviewed_by=None if row["reviewed_by"] is None else str(row["reviewed_by"]),
            reason=str(row["reason"]),
            verified_on=str(row["verified_on"]),
        )

    async def approved_catalog_reviews(self, guild_id: str) -> list[CatalogReview]:
        """Return the newest approved manual override for each course code."""
        async with self._db().execute(
            """
            SELECT code, term, decision, title, program, source_url,
                   reviewed_by, reason, verified_on
            FROM course_catalog_reviews
            WHERE guild_id = ? AND decision = 'approved'
            ORDER BY updated_at, code
            """,
            (guild_id,),
        ) as cursor:
            rows = await cursor.fetchall()
        latest: dict[str, CatalogReview] = {}
        for row in rows:
            review = CatalogReview(
                code=str(row["code"]),
                term=str(row["term"]),
                decision=str(row["decision"]),
                title=str(row["title"]),
                program=str(row["program"]),
                source_url=str(row["source_url"]),
                reviewed_by=None if row["reviewed_by"] is None else str(row["reviewed_by"]),
                reason=str(row["reason"]),
                verified_on=str(row["verified_on"]),
            )
            latest[review.code] = review
        return list(latest.values())

    @serialized_write
    async def review_unlisted_course(
        self,
        *,
        guild_id: str,
        code: str,
        term: str,
        decision: str,
        title: str,
        program: str,
        source_url: str,
        actor_id: str,
        reason: str,
    ) -> CatalogReview:
        """Approve or reject one current-term demand for an unlisted course."""
        if decision not in {"approved", "rejected"}:
            raise CourseManagerError(ErrorCode.UNSUPPORTED, "unsupported review decision")
        now = utc_now()
        verified_on = datetime.now(UTC).date().isoformat()
        db = self._db()
        await db.execute("BEGIN IMMEDIATE")
        try:
            cursor = await db.execute(
                "SELECT code FROM courses WHERE guild_id = ? AND code = ?",
                (guild_id, code),
            )
            if await cursor.fetchone() is None:
                raise CourseManagerError(ErrorCode.COURSE_NOT_FOUND, "course request was not found")
            await cursor.close()
            if decision == "approved":
                await db.execute(
                    """
                    UPDATE courses
                    SET title = ?, program = ?, updated_at = ?
                    WHERE guild_id = ? AND code = ? AND channel_id IS NULL
                    """,
                    (title, program, now, guild_id, code),
                )
            else:
                await db.execute(
                    """
                    UPDATE requests
                    SET status = 'rejected'
                    WHERE guild_id = ? AND code = ? AND term = ? AND status = 'pending'
                    """,
                    (guild_id, code, term),
                )
            await db.execute(
                """
                INSERT INTO course_catalog_reviews (
                    guild_id, code, term, decision, title, program, source_url,
                    reviewed_by, reason, verified_on, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(guild_id, code, term) DO UPDATE SET
                    decision = excluded.decision,
                    title = excluded.title,
                    program = excluded.program,
                    source_url = excluded.source_url,
                    reviewed_by = excluded.reviewed_by,
                    reason = excluded.reason,
                    verified_on = excluded.verified_on,
                    updated_at = excluded.updated_at
                """,
                (
                    guild_id,
                    code,
                    term,
                    decision,
                    title,
                    program,
                    source_url,
                    actor_id,
                    reason,
                    verified_on,
                    now,
                    now,
                ),
            )
            await self._audit(
                guild_id=guild_id,
                actor_id=actor_id,
                action=f"catalog.review.{decision}",
                code=code,
                reason=reason,
            )
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        review = await self.catalog_review(guild_id, code, term)
        if review is None:
            raise RuntimeError("catalog review did not persist")
        return review

    async def pending_requester_ids(self, guild_id: str, code: str, term: str) -> tuple[str, ...]:
        async with self._db().execute(
            """
            SELECT user_id FROM requests
            WHERE guild_id = ? AND code = ? AND term = ? AND status = 'pending'
            ORDER BY created_at, user_id
            """,
            (guild_id, code, term),
        ) as cursor:
            rows = await cursor.fetchall()
        return tuple(str(row["user_id"]) for row in rows)

    async def managed_courses_for_term(self, guild_id: str, term: str) -> list[ManagedCourse]:
        """Return all active or term-associated lifecycle state for a close."""
        async with self._db().execute(
            """
            SELECT c.code, c.title, c.program, c.channel_id, c.status,
                   c.keep, c.moderation_hold
            FROM courses c
            WHERE c.guild_id = ?
              AND (
                c.status IN ('active', 'needs_repair')
                OR EXISTS (
                  SELECT 1 FROM course_terms ct
                  WHERE ct.guild_id = c.guild_id
                    AND ct.code = c.code
                    AND ct.term = ?
                )
              )
            ORDER BY c.code
            """,
            (guild_id, term),
        ) as cursor:
            rows = await cursor.fetchall()
        managed: list[ManagedCourse] = []
        for row in rows:
            async with self._db().execute(
                """
                SELECT ct.term
                FROM course_terms ct
                JOIN terms t ON t.guild_id = ct.guild_id AND t.name = ct.term
                WHERE ct.guild_id = ? AND ct.code = ? AND t.state != 'closed'
                ORDER BY ct.term
                """,
                (guild_id, row["code"]),
            ) as cursor:
                term_rows = await cursor.fetchall()
            channel_id = row["channel_id"]
            managed.append(
                ManagedCourse(
                    code=str(row["code"]),
                    title=str(row["title"]),
                    program=str(row["program"]),
                    channel_id=None if channel_id is None else str(channel_id),
                    status=str(row["status"]),
                    terms=frozenset(str(item["term"]) for item in term_rows),
                    kept=bool(row["keep"]),
                    held=bool(row["moderation_hold"]),
                    needs_repair=str(row["status"]) == "needs_repair" or channel_id is None,
                )
            )
        return managed

    @serialized_write
    async def set_course_state(
        self,
        *,
        guild_id: str,
        code: str,
        term: str,
        channel_id: str,
        status: str,
        actor_id: str,
        reason: str,
        fulfill_requests: bool = False,
    ) -> None:
        """Commit an independently verified Discord lifecycle result."""
        if status not in {"active", "archived", "needs_repair"}:
            raise CourseManagerError(ErrorCode.UNSUPPORTED, "unsupported course state")
        now = utc_now()
        db = self._db()
        await db.execute("BEGIN IMMEDIATE")
        try:
            cursor = await db.execute(
                """
                UPDATE courses
                SET channel_id = ?, status = ?, updated_at = ?
                WHERE guild_id = ? AND code = ?
                """,
                (channel_id, status, now, guild_id, code),
            )
            if cursor.rowcount == 0:
                raise CourseManagerError(ErrorCode.NEEDS_REPAIR, "course is not registered")
            await db.execute(
                """
                INSERT INTO course_terms (guild_id, code, term, added_at, actor_id)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(guild_id, code, term) DO NOTHING
                """,
                (guild_id, code, term, now, actor_id),
            )
            if fulfill_requests:
                await db.execute(
                    """
                    UPDATE requests
                    SET status = 'fulfilled'
                    WHERE guild_id = ? AND code = ? AND term = ? AND status = 'pending'
                    """,
                    (guild_id, code, term),
                )
            await self._audit(
                guild_id=guild_id,
                actor_id=actor_id,
                action=f"course.state.{status}",
                code=code,
                reason=reason,
            )
            await db.commit()
        except Exception:
            await db.rollback()
            raise

    @serialized_write
    async def set_course_policy(
        self,
        *,
        guild_id: str,
        code: str,
        policy: str,
        actor_id: str,
        reason: str,
    ) -> CourseRecord:
        """Set one exceptional keep/hold policy for term-close planning."""
        policies = {
            "keep-active": (1, 0),
            "hold": (0, 1),
            "clear": (0, 0),
        }
        if policy not in policies:
            raise CourseManagerError(ErrorCode.UNSUPPORTED, "unsupported course policy")
        keep, hold = policies[policy]
        db = self._db()
        await db.execute("BEGIN IMMEDIATE")
        try:
            cursor = await db.execute(
                """
                UPDATE courses
                SET keep = ?, moderation_hold = ?, updated_at = ?
                WHERE guild_id = ? AND code = ?
                """,
                (keep, hold, utc_now(), guild_id, code),
            )
            if cursor.rowcount == 0:
                raise CourseManagerError(ErrorCode.COURSE_NOT_FOUND, "course is not registered")
            await self._audit(
                guild_id=guild_id,
                actor_id=actor_id,
                action=f"course.policy.{policy}",
                code=code,
                reason=reason,
            )
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        record = await self.get_course(guild_id, code)
        if record is None:
            raise RuntimeError("course policy did not persist")
        return record

    @serialized_write
    async def adopt_course(
        self,
        *,
        guild_id: str,
        code: str,
        title: str,
        program: str,
        channel_id: str,
        term: str,
        actor_id: str,
        status: str,
        reason: str,
    ) -> CourseRecord:
        now = utc_now()
        db = self._db()
        await db.execute("BEGIN IMMEDIATE")
        try:
            existing = await self.get_course(guild_id, code)
            if existing is not None and existing.channel_id not in {None, channel_id}:
                raise CourseManagerError(
                    ErrorCode.DUPLICATE_MAPPING,
                    f"{code} already maps to a different channel",
                )
            async with db.execute(
                "SELECT code FROM courses WHERE guild_id = ? AND channel_id = ? AND code != ?",
                (guild_id, channel_id, code),
            ) as cursor:
                conflict = await cursor.fetchone()
            if conflict is not None:
                raise CourseManagerError(
                    ErrorCode.DUPLICATE_MAPPING,
                    "that Discord channel is already mapped to another course",
                )
            await db.execute(
                """
                INSERT INTO courses (
                    guild_id, code, title, program, channel_id, status,
                    keep, moderation_hold, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                ON CONFLICT(guild_id, code) DO UPDATE SET
                    title = excluded.title,
                    program = excluded.program,
                    channel_id = excluded.channel_id,
                    status = excluded.status,
                    updated_at = excluded.updated_at
                """,
                (guild_id, code, title, program, channel_id, status, now, now),
            )
            await db.execute(
                """
                INSERT INTO course_terms (guild_id, code, term, added_at, actor_id)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(guild_id, code, term) DO NOTHING
                """,
                (guild_id, code, term, now, actor_id),
            )
            await db.execute(
                """
                UPDATE requests
                SET status = 'fulfilled'
                WHERE guild_id = ? AND code = ? AND term = ? AND status = 'pending'
                """,
                (guild_id, code, term),
            )
            await self._audit(
                guild_id=guild_id,
                actor_id=actor_id,
                action="course.adopt",
                code=code,
                reason=f"{reason}; mapped channel {channel_id} as {status}",
            )
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        course = await self.get_course(guild_id, code)
        if course is None:
            raise RuntimeError("adoption did not persist")
        return course

    @serialized_write
    async def associate_course_term(
        self,
        *,
        guild_id: str,
        code: str,
        term: str,
        actor_id: str,
    ) -> None:
        """Record current-term interest for an already active course."""
        now = utc_now()
        await self._db().execute("BEGIN IMMEDIATE")
        try:
            await self._db().execute(
                """
                INSERT INTO course_terms (guild_id, code, term, added_at, actor_id)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(guild_id, code, term) DO NOTHING
                """,
                (guild_id, code, term, now, actor_id),
            )
            await self._db().commit()
        except sqlite3.Error as exc:
            await self._db().rollback()
            raise CourseManagerError(
                ErrorCode.NEEDS_REPAIR, f"database operation failed: {exc}"
            ) from exc

    @serialized_write
    async def record_request(
        self,
        *,
        guild_id: str,
        user_id: str,
        code: str,
        title: str,
        program: str,
        term: str,
        daily_limit: int,
        kind: str,
    ) -> RequestResult:
        now = utc_now()
        day_key = datetime.now(UTC).date().isoformat()
        db = self._db()
        await db.execute("BEGIN IMMEDIATE")
        try:
            await db.execute(
                """
                INSERT INTO courses (
                    guild_id, code, title, program, channel_id, status,
                    keep, moderation_hold, created_at, updated_at
                ) VALUES (?, ?, ?, ?, NULL, 'requested', 0, 0, ?, ?)
                ON CONFLICT(guild_id, code) DO NOTHING
                """,
                (guild_id, code, title, program, now, now),
            )
            duplicate = await db.execute(
                """
                SELECT id FROM requests
                WHERE guild_id = ? AND code = ? AND term = ? AND user_id = ? AND kind = ?
                """,
                (guild_id, code, term, user_id, kind),
            )
            duplicate_row = await duplicate.fetchone()
            if duplicate_row is not None:
                await duplicate.close()
                async with db.execute(
                    """
                    SELECT user_id FROM requests
                    WHERE guild_id = ? AND code = ? AND term = ? AND kind = ?
                      AND status = 'pending'
                    ORDER BY created_at, user_id
                    """,
                    (guild_id, code, term, kind),
                ) as cursor:
                    rows = await cursor.fetchall()
                voters = tuple(str(row["user_id"]) for row in rows)
                await db.commit()
                return RequestResult(
                    request_id=str(duplicate_row["id"]),
                    charged=False,
                    requester_ids=voters,
                )
            await duplicate.close()

            async with db.execute(
                """
                SELECT COUNT(*) AS used FROM requests
                WHERE guild_id = ? AND user_id = ? AND day_key = ? AND kind = ?
                """,
                (guild_id, user_id, day_key, kind),
            ) as cursor:
                quota_row = await cursor.fetchone()
            if quota_row is None:
                raise CourseManagerError(ErrorCode.NEEDS_REPAIR, "quota query returned no result")
            if int(quota_row["used"]) >= daily_limit:
                raise CourseManagerError(
                    ErrorCode.QUOTA_EXCEEDED,
                    "daily request limit reached",
                )

            request_id = str(uuid.uuid4())
            await db.execute(
                """
                INSERT INTO requests (
                    id, guild_id, code, term, user_id, kind, status, day_key, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (request_id, guild_id, code, term, user_id, kind, day_key, now),
            )
            await db.execute(
                """
                INSERT INTO course_terms (guild_id, code, term, added_at, actor_id)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(guild_id, code, term) DO NOTHING
                """,
                (guild_id, code, term, now, user_id),
            )
            await self._audit(
                guild_id=guild_id,
                actor_id=user_id,
                action=f"course.request.{kind}",
                code=code,
                reason=f"request recorded for {term}",
            )
            async with db.execute(
                """
                SELECT user_id FROM requests
                WHERE guild_id = ? AND code = ? AND term = ? AND kind = ?
                  AND status = 'pending'
                ORDER BY created_at, user_id
                """,
                (guild_id, code, term, kind),
            ) as cursor:
                rows = await cursor.fetchall()
            voters = tuple(str(row["user_id"]) for row in rows)
            await db.commit()
            return RequestResult(
                request_id=request_id,
                charged=True,
                requester_ids=voters,
            )
        except sqlite3.Error as exc:
            await db.rollback()
            raise CourseManagerError(
                ErrorCode.NEEDS_REPAIR, f"database operation failed: {exc}"
            ) from exc
        except Exception:
            await db.rollback()
            raise

    @serialized_write
    async def claim_operation(
        self,
        guild_id: str,
        code: str,
        action: str,
        detail: str,
        idempotency_key: str,
    ) -> OperationClaim:
        now = utc_now()
        db = self._db()
        await db.execute("BEGIN IMMEDIATE")
        try:
            async with db.execute(
                """
                SELECT id, state, updated_at
                FROM operations
                WHERE idempotency_key = ?
                """,
                (idempotency_key,),
            ) as cursor:
                existing = await cursor.fetchone()
            if existing is None:
                operation_id = str(uuid.uuid4())
                await db.execute(
                    """
                    INSERT INTO operations (
                        id, idempotency_key, guild_id, code, action, state,
                        external_id, detail, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, 'intent', NULL, ?, ?, ?)
                    """,
                    (
                        operation_id,
                        idempotency_key,
                        guild_id,
                        code,
                        action,
                        detail,
                        now,
                        now,
                    ),
                )
                await db.commit()
                return OperationClaim(operation_id, "intent", True)

            operation_id = str(existing["id"])
            state = str(existing["state"])
            if state == "succeeded":
                await db.commit()
                return OperationClaim(operation_id, state, False)
            updated_at = datetime.fromisoformat(str(existing["updated_at"]).replace("Z", "+00:00"))
            retryable_intent = state == "needs_repair" or (
                state == "intent" and datetime.now(UTC) - updated_at >= timedelta(minutes=5)
            )
            if retryable_intent:
                await db.execute(
                    """
                    UPDATE operations
                    SET state = 'intent', detail = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (detail, now, operation_id),
                )
                await db.commit()
                return OperationClaim(operation_id, "intent", True)
            await db.commit()
            return OperationClaim(operation_id, state, False)
        except Exception:
            await db.rollback()
            raise

    @serialized_write
    async def finish_operation(
        self,
        operation_id: str,
        *,
        succeeded: bool,
        external_id: str | None = None,
        detail: str | None = None,
    ) -> None:
        await self._db().execute(
            """
            UPDATE operations
            SET state = ?, external_id = ?, detail = COALESCE(?, detail), updated_at = ?
            WHERE id = ?
            """,
            (
                "succeeded" if succeeded else "needs_repair",
                external_id,
                detail,
                utc_now(),
                operation_id,
            ),
        )
        await self._db().commit()

    async def operation(self, operation_id: str) -> dict[str, str | None] | None:
        async with self._db().execute(
            """
            SELECT id, idempotency_key, guild_id, code, action, state, external_id,
                   detail, created_at, updated_at
            FROM operations WHERE id = ?
            """,
            (operation_id,),
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None
        columns = (
            "id",
            "idempotency_key",
            "guild_id",
            "code",
            "action",
            "state",
            "external_id",
            "detail",
            "created_at",
            "updated_at",
        )
        return {key: None if row[key] is None else str(row[key]) for key in columns}

    @serialized_write
    async def apply_retention(self) -> None:
        """Apply documented retention to resolved metadata only."""
        now = datetime.now(UTC)
        request_cutoff = (
            (now - timedelta(days=90)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        )
        audit_cutoff = (
            (now - timedelta(days=180)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        )
        db = self._db()
        await db.execute("BEGIN IMMEDIATE")
        try:
            await db.execute(
                """
                DELETE FROM requests
                WHERE status != 'pending' AND created_at < ?
                """,
                (request_cutoff,),
            )
            await db.execute("DELETE FROM audit WHERE created_at < ?", (audit_cutoff,))
            await db.execute(
                """
                DELETE FROM operations
                WHERE state = 'succeeded' AND updated_at < ?
                """,
                (audit_cutoff,),
            )
            await db.execute(
                """
                DELETE FROM course_catalog_reviews
                WHERE decision = 'rejected' AND updated_at < ?
                  AND EXISTS (
                    SELECT 1 FROM terms
                    WHERE terms.guild_id = course_catalog_reviews.guild_id
                      AND terms.name = course_catalog_reviews.term
                      AND terms.state = 'closed'
                  )
                """,
                (request_cutoff,),
            )
            await db.execute(
                """
                UPDATE course_catalog_reviews
                SET reviewed_by = NULL, updated_at = ?
                WHERE decision = 'approved'
                  AND reviewed_by IS NOT NULL
                  AND created_at < ?
                """,
                (utc_now(), audit_cutoff),
            )
            await db.execute(
                """
                UPDATE course_terms
                SET actor_id = NULL
                WHERE actor_id IS NOT NULL AND added_at < ?
                """,
                (audit_cutoff,),
            )
            await db.commit()
        except Exception:
            await db.rollback()
            raise

    async def _audit(
        self,
        *,
        guild_id: str,
        actor_id: str,
        action: str,
        code: str | None,
        reason: str,
    ) -> None:
        await self._db().execute(
            """
            INSERT INTO audit (id, guild_id, actor_id, action, code, reason, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), guild_id, actor_id, action, code, reason, utc_now()),
        )
