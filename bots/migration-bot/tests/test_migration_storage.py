from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from migration_bot.errors import MigrationBotError
from migration_bot.storage import Storage


@pytest.mark.asyncio
async def test_publication_is_idempotent_and_updates_changed_content(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "migration.sqlite") as storage:
        first = await storage.claim_publication(
            guild_id="1" * 18,
            entry_id="systems-guide",
            content_hash="a" * 64,
            destination_alias="systems",
            channel_id="2" * 18,
            operator_id="3" * 18,
        )
        assert first.should_publish is True
        await storage.finish_publication(first.id, succeeded=True, message_id="4" * 18)

        duplicate = await storage.claim_publication(
            guild_id="1" * 18,
            entry_id="systems-guide",
            content_hash="a" * 64,
            destination_alias="systems",
            channel_id="2" * 18,
            operator_id="3" * 18,
        )
        assert duplicate.should_publish is False
        assert duplicate.message_id == "4" * 18

        changed = await storage.claim_publication(
            guild_id="1" * 18,
            entry_id="systems-guide",
            content_hash="b" * 64,
            destination_alias="systems",
            channel_id="2" * 18,
            operator_id="3" * 18,
        )
        assert changed.should_publish is True
        assert changed.message_id == "4" * 18


@pytest.mark.asyncio
async def test_destination_change_requires_repair_instead_of_duplicate_post(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "migration.sqlite") as storage:
        claim = await storage.claim_publication(
            guild_id="1" * 18,
            entry_id="systems-guide",
            content_hash="a" * 64,
            destination_alias="systems",
            channel_id="2" * 18,
            operator_id="3" * 18,
        )
        await storage.finish_publication(claim.id, succeeded=True, message_id="4" * 18)

        with pytest.raises(MigrationBotError, match="destination changed"):
            await storage.claim_publication(
                guild_id="1" * 18,
                entry_id="systems-guide",
                content_hash="b" * 64,
                destination_alias="other-programs",
                channel_id="5" * 18,
                operator_id="3" * 18,
            )


@pytest.mark.asyncio
async def test_failed_publication_is_retryable(tmp_path: Path) -> None:
    async with Storage(tmp_path / "migration.sqlite") as storage:
        claim = await storage.claim_publication(
            guild_id="1" * 18,
            entry_id="systems-guide",
            content_hash="a" * 64,
            destination_alias="systems",
            channel_id="2" * 18,
            operator_id="3" * 18,
        )
        await storage.finish_publication(
            claim.id, succeeded=False, detail="Discord response timed out"
        )
        retry = await storage.claim_publication(
            guild_id="1" * 18,
            entry_id="systems-guide",
            content_hash="a" * 64,
            destination_alias="systems",
            channel_id="2" * 18,
            operator_id="3" * 18,
        )
        assert retry.should_publish is True
        assert retry.id == claim.id


@pytest.mark.asyncio
async def test_publication_retention_removes_old_operator_id(
    tmp_path: Path,
) -> None:
    async with Storage(tmp_path / "migration.sqlite") as storage:
        claim = await storage.claim_publication(
            guild_id="1" * 18,
            entry_id="systems-guide",
            content_hash="a" * 64,
            destination_alias="systems",
            channel_id="2" * 18,
            operator_id="3" * 18,
        )
        await storage.finish_publication(claim.id, succeeded=True, message_id="4" * 18)
        old = (
            (datetime.now(UTC) - timedelta(days=181))
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
        await storage._db().execute(
            "UPDATE publications SET created_at = ? WHERE id = ?",
            (old, claim.id),
        )
        await storage._db().commit()

        await storage.apply_retention()

        async with storage._db().execute(
            "SELECT operator_id FROM publications WHERE id = ?",
            (claim.id,),
        ) as cursor:
            row = await cursor.fetchone()
        assert row is not None
        assert row["operator_id"] is None
