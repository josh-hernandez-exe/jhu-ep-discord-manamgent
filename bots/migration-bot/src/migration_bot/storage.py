"""Durable publication state for the migration publisher."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import wraps
from pathlib import Path
from typing import Concatenate, Final, cast

import aiosqlite

from .errors import ErrorCode, MigrationBotError


def serialized_write[**P, R](
    method: Callable[Concatenate[Storage, P], Awaitable[R]],
) -> Callable[Concatenate[Storage, P], Awaitable[R]]:
    """Serialize complete database transactions on the shared connection."""

    @wraps(method)
    async def wrapper(self: Storage, *args: P.args, **kwargs: P.kwargs) -> R:
        async with self._write_lock:
            return await method(self, *args, **kwargs)

    return cast(Callable[Concatenate["Storage", P], Awaitable[R]], wrapper)


SCHEMA: Final = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS publications (
    id TEXT NOT NULL PRIMARY KEY,
    guild_id TEXT NOT NULL,
    entry_id TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    destination_alias TEXT NOT NULL,
    channel_id TEXT NOT NULL,
    message_id TEXT,
    state TEXT NOT NULL CHECK (state IN ('intent', 'succeeded', 'needs_repair')),
    operator_id TEXT,
    detail TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (guild_id, entry_id)
);
CREATE INDEX IF NOT EXISTS publications_repair
ON publications (state, updated_at);
"""


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True, slots=True)
class PublicationClaim:
    id: str
    state: str
    should_publish: bool
    message_id: str | None


@dataclass(frozen=True, slots=True)
class Publication:
    id: str
    guild_id: str
    entry_id: str
    content_hash: str
    destination_alias: str
    channel_id: str
    message_id: str | None
    state: str
    detail: str | None
    created_at: str
    updated_at: str


class Storage:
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
    async def claim_publication(
        self,
        *,
        guild_id: str,
        entry_id: str,
        content_hash: str,
        destination_alias: str,
        channel_id: str,
        operator_id: str,
    ) -> PublicationClaim:
        now = utc_now()
        db = self._db()
        await db.execute("BEGIN IMMEDIATE")
        try:
            async with db.execute(
                """
                SELECT id, content_hash, state, message_id, channel_id
                FROM publications
                WHERE guild_id = ? AND entry_id = ?
                """,
                (guild_id, entry_id),
            ) as cursor:
                existing = await cursor.fetchone()
            if existing is None:
                publication_id = str(uuid.uuid4())
                await db.execute(
                    """
                    INSERT INTO publications (
                        id, guild_id, entry_id, content_hash, destination_alias,
                        channel_id, message_id, state, operator_id, detail,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, NULL, 'intent', ?, NULL, ?, ?)
                    """,
                    (
                        publication_id,
                        guild_id,
                        entry_id,
                        content_hash,
                        destination_alias,
                        channel_id,
                        operator_id,
                        now,
                        now,
                    ),
                )
                await db.commit()
                return PublicationClaim(publication_id, "intent", True, None)

            publication_id = str(existing["id"])
            state = str(existing["state"])
            message_id = None if existing["message_id"] is None else str(existing["message_id"])
            same_destination = str(existing["channel_id"]) == channel_id
            same_content = str(existing["content_hash"]) == content_hash
            if not same_destination and message_id is not None:
                raise MigrationBotError(
                    ErrorCode.NEEDS_REPAIR,
                    "destination changed after publication; reconcile the old message first",
                )
            if (
                same_destination
                and same_content
                and state == "succeeded"
                and message_id is not None
            ):
                await db.commit()
                return PublicationClaim(publication_id, "succeeded", False, message_id)
            await db.execute(
                """
                UPDATE publications
                SET content_hash = ?, destination_alias = ?, channel_id = ?,
                    state = 'intent', operator_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    content_hash,
                    destination_alias,
                    channel_id,
                    operator_id,
                    now,
                    publication_id,
                ),
            )
            await db.commit()
            return PublicationClaim(publication_id, "intent", True, message_id)
        except Exception:
            await db.rollback()
            raise

    @serialized_write
    async def finish_publication(
        self,
        publication_id: str,
        *,
        succeeded: bool,
        message_id: str | None = None,
        detail: str | None = None,
    ) -> None:
        cursor = await self._db().execute(
            """
            UPDATE publications
            SET state = ?, message_id = COALESCE(?, message_id),
                detail = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                "succeeded" if succeeded else "needs_repair",
                message_id,
                detail,
                utc_now(),
                publication_id,
            ),
        )
        if cursor.rowcount == 0:
            raise MigrationBotError(ErrorCode.NEEDS_REPAIR, "publication operation was not found")
        await self._db().commit()

    async def publication(self, guild_id: str, entry_id: str) -> Publication | None:
        async with self._db().execute(
            """
            SELECT id, guild_id, entry_id, content_hash, destination_alias,
                   channel_id, message_id, state, detail, created_at, updated_at
            FROM publications WHERE guild_id = ? AND entry_id = ?
            """,
            (guild_id, entry_id),
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None
        return Publication(
            id=str(row["id"]),
            guild_id=str(row["guild_id"]),
            entry_id=str(row["entry_id"]),
            content_hash=str(row["content_hash"]),
            destination_alias=str(row["destination_alias"]),
            channel_id=str(row["channel_id"]),
            message_id=(None if row["message_id"] is None else str(row["message_id"])),
            state=str(row["state"]),
            detail=None if row["detail"] is None else str(row["detail"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    @serialized_write
    async def apply_retention(self) -> None:
        """Remove operator IDs from old publication records after 180 days."""
        cutoff = (
            (datetime.now(UTC) - timedelta(days=180))
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
        await self._db().execute(
            """
            UPDATE publications
            SET operator_id = NULL
            WHERE operator_id IS NOT NULL AND created_at < ?
            """,
            (cutoff,),
        )
        await self._db().commit()
