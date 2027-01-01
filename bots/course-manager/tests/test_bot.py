from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import discord
import pytest

from course_manager.bot import (
    CourseManagerBot,
    CourseManagerCog,
    _is_mod,
    _manual_source_url,
)
from course_manager.config import Settings
from course_manager.errors import CourseManagerError, ErrorCode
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


@pytest.mark.asyncio
async def test_due_term_processing_does_not_require_guild_when_nothing_is_due(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings.model_validate(BASE)
    bot = discord.Client(intents=discord.Intents.none())

    async with Storage(tmp_path / "test.sqlite") as storage:
        cog = CourseManagerCog(bot, settings, storage, {})
        configured_guild = Mock(side_effect=AssertionError("guild lookup was not expected"))
        monkeypatch.setattr(cog.adapter, "configured_guild", configured_guild)

        await cog.process_due_terms()

        configured_guild.assert_not_called()


@pytest.mark.asyncio
async def test_lifecycle_waits_for_unavailable_configured_guild() -> None:
    bot = Mock(spec=CourseManagerBot)
    bot.settings = Settings.model_validate(BASE)
    bot.course_manager = Mock(spec=CourseManagerCog)
    bot.course_manager.process_due_terms = AsyncMock(
        side_effect=CourseManagerError(ErrorCode.WRONG_GUILD, "guild unavailable")
    )

    await CourseManagerBot.run_lifecycle_once(bot)

    bot.course_manager.process_due_terms.assert_awaited_once()


@pytest.mark.asyncio
async def test_unlisted_course_alert_is_sent_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings.model_validate(BASE)
    bot = discord.Client(intents=discord.Intents.none())

    async with Storage(tmp_path / "test.sqlite") as storage:
        cog = CourseManagerCog(bot, settings, storage, {})
        post = AsyncMock(return_value="8" * 18)
        monkeypatch.setattr(cog.adapter, "post_operator_message", post)

        first = await cog.request_manual_review(
            code="999.999",
            title="New Systems Course",
            term="2027-spring",
            eligible_count=2,
        )
        duplicate = await cog.request_manual_review(
            code="999.999",
            title="New Systems Course",
            term="2027-spring",
            eligible_count=2,
        )

        assert first.id == duplicate.id
        assert first.state == "succeeded"
        post.assert_awaited_once()


def test_operator_commands_are_restricted_to_bot_admin() -> None:
    settings = Settings.model_validate(BASE)
    bot = discord.Client(intents=discord.Intents.none())
    cog = CourseManagerCog(bot, settings, Mock(spec=Storage), {})
    interaction = Mock(spec=discord.Interaction)
    interaction.channel = Mock()
    interaction.channel.id = int(settings.bot_admin_channel_id)
    interaction.channel.parent_id = None

    cog.require_operator_channel(interaction)

    interaction.channel.id = int(settings.course_requests_channel_id)
    with pytest.raises(CourseManagerError):
        cog.require_operator_channel(interaction)


def test_faculty_is_not_implicitly_a_course_operator() -> None:
    settings = Settings.model_validate(BASE)
    member = Mock(spec=discord.Member)
    member.guild_permissions = Mock()
    member.guild_permissions.administrator = False
    faculty_role = Mock()
    faculty_role.id = 123456789012345685
    member.roles = [faculty_role]

    assert _is_mod(member, settings) is False


def test_pending_members_cannot_use_course_commands() -> None:
    settings = Settings.model_validate(BASE)
    bot = discord.Client(intents=discord.Intents.none())
    cog = CourseManagerCog(bot, settings, Mock(spec=Storage), {})
    guild = Mock(spec=discord.Guild)
    guild.id = int(settings.guild_id)
    member = Mock(spec=discord.Member)
    member.bot = False
    member.pending = True
    member.is_timed_out.return_value = False
    interaction = Mock(spec=discord.Interaction)
    interaction.guild = guild
    interaction.user = member

    with pytest.raises(CourseManagerError):
        cog.require_member(interaction)


def test_manual_catalog_source_cannot_store_authenticated_sis_url() -> None:
    assert _manual_source_url("https://ep.jhu.edu/courses/").startswith("https://ep.jhu.edu/")
    with pytest.raises(CourseManagerError):
        _manual_source_url("https://sis.jhu.edu/sswf/v/course-search/")
