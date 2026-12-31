from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import discord
import pytest

from course_manager.bot import CourseManagerCog
from course_manager.config import Settings
from course_manager.storage import Storage

BASE = {
    "DISCORD_TOKEN": "test-token",
    "COURSE_MANAGER_GUILD_ID": "123456789012345678",
    "COURSE_MANAGER_ADMIN_ROLE_ID": "123456789012345679",
    "COURSE_MANAGER_MODERATOR_ROLE_ID": "123456789012345680",
    "COURSE_MANAGER_ARCHIVE_ACCESS_ROLE_ID": "123456789012345681",
    "COURSE_MANAGER_BOT_ADMIN_CHANNEL_ID": "123456789012345683",
    "COURSE_MANAGER_COURSE_REQUESTS_CHANNEL_ID": "123456789012345684",
}


@pytest.mark.asyncio
async def test_due_term_archives_course_and_closes_after_verified_move(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings.model_validate(BASE)
    bot = discord.Client(intents=discord.Intents.none())
    guild = Mock(spec=discord.Guild)
    channel = Mock(spec=discord.TextChannel)
    channel.id = int("9" * 18)
    term = "2027-spring"
    today = datetime.now(UTC).date()

    async with Storage(tmp_path / "test.sqlite") as storage:
        await storage.set_current_term(
            settings.guild_id, term, date(today.year, today.month, today.day)
        )
        await storage.adopt_course(
            guild_id=settings.guild_id,
            code="535.641",
            title="Mathematical Methods",
            program="Applied and Computational Mathematics",
            channel_id=str(channel.id),
            term=term,
            actor_id="2" * 18,
            status="active",
            reason="scheduler integration fixture",
        )
        cog = CourseManagerCog(bot, settings, storage, {})
        move = AsyncMock(return_value=channel)
        lifecycle_notice = AsyncMock(return_value="8" * 18)
        completion_notice = AsyncMock(return_value="7" * 18)
        monkeypatch.setattr(cog.adapter, "configured_guild", lambda: guild)
        monkeypatch.setattr(cog.adapter, "move_course_channel", move)
        monkeypatch.setattr(cog.adapter, "post_course_lifecycle_notice", lifecycle_notice)
        monkeypatch.setattr(cog.adapter, "post_operator_message", completion_notice)

        await cog.process_due_terms()

        assert move.await_args is not None
        move.assert_awaited_once_with(
            guild,
            str(channel.id),
            "archived",
            move.await_args.args[3],
        )
        lifecycle_notice.assert_awaited_once()
        completion_notice.assert_awaited_once()
        record = await storage.get_course(settings.guild_id, "535.641")
        assert record is not None
        assert record.status == "archived"
        assert await storage.due_terms(settings.guild_id, today) == []
