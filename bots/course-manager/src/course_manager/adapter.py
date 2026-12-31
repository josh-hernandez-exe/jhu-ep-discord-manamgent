"""Narrow Discord API adapter."""

from __future__ import annotations

from collections.abc import Sequence

import discord

from .catalog import Course
from .config import Settings
from .errors import CourseManagerError, ErrorCode


class DiscordAdapter:
    """Only module that performs Discord mutations."""

    def __init__(self, bot: discord.Client, settings: Settings) -> None:
        self.bot = bot
        self.settings = settings

    def configured_guild(self) -> discord.Guild:
        guild = self.bot.get_guild(int(self.settings.guild_id))
        if guild is None:
            raise CourseManagerError(ErrorCode.WRONG_GUILD, "configured guild is unavailable")
        return guild

    async def configured_text_channel(self, channel_id: str) -> discord.TextChannel:
        guild = self.configured_guild()
        channel = guild.get_channel(int(channel_id))
        if channel is None:
            fetched = await guild.fetch_channel(int(channel_id))
            if not isinstance(fetched, discord.TextChannel):
                raise CourseManagerError(
                    ErrorCode.CHANNEL_MISSING,
                    "configured destination channel is unavailable",
                )
            channel = fetched
        if not isinstance(channel, discord.TextChannel) or channel.guild.id != guild.id:
            raise CourseManagerError(
                ErrorCode.CHANNEL_MISSING, "configured destination channel is unavailable"
            )
        return channel

    async def eligible_member(self, guild: discord.Guild, user_id: int) -> discord.Member:
        try:
            member = await guild.fetch_member(user_id)
        except discord.NotFound as exc:
            raise CourseManagerError(
                ErrorCode.MEMBER_INELIGIBLE, "member is no longer in this server"
            ) from exc
        if member.bot or member.pending or member.is_timed_out():
            raise CourseManagerError(
                ErrorCode.MEMBER_INELIGIBLE,
                "member must be an accepted, active human member",
            )
        return member

    async def post_request_alert(
        self,
        *,
        course: Course,
        term: str,
        eligible_count: int,
        operation_id: str,
    ) -> str:
        channel = await self.configured_text_channel(self.settings.mod_queue_channel_id)
        text = (
            f"Course request ready for review: {course.code} - {course.title}\n"
            f"Term: {term}\nEligible distinct requests: {eligible_count}\n"
            f"Operation: {operation_id}\n"
            "No Discord channel was created or permission changed."
        )
        message = await channel.send(
            content=text,
            allowed_mentions=discord.AllowedMentions.none(),
        )
        return str(message.id)

    async def post_operator_message(
        self, content: str, *, destination_id: str | None = None
    ) -> str:
        target = destination_id or self.settings.bot_admin_channel_id
        channel = await self.configured_text_channel(target)
        message = await channel.send(
            content=content,
            allowed_mentions=discord.AllowedMentions.none(),
        )
        return str(message.id)

    async def toggle_archive_access(self, member: discord.Member, enabled: bool) -> bool:
        role = member.guild.get_role(int(self.settings.archive_access_role_id))
        if role is None:
            raise CourseManagerError(
                ErrorCode.NEEDS_REPAIR, "configured Archive Access role is missing"
            )
        has_role = role in member.roles
        if enabled and not has_role:
            await member.add_roles(role, reason="Member requested Archive Access")
            return True
        if not enabled and has_role:
            await member.remove_roles(role, reason="Member removed Archive Access")
            return True
        return False

    async def validate_adoption_channel(
        self, guild: discord.Guild, channel_id: int, status: str
    ) -> discord.TextChannel:
        channel = guild.get_channel(channel_id)
        if channel is None:
            try:
                fetched = await guild.fetch_channel(channel_id)
            except discord.NotFound as exc:
                raise CourseManagerError(
                    ErrorCode.CHANNEL_MISSING, "Discord channel is missing"
                ) from exc
            if not isinstance(fetched, discord.TextChannel):
                raise CourseManagerError(
                    ErrorCode.CATEGORY_MISMATCH,
                    "course mapping must target a text channel",
                )
            channel = fetched
        if not isinstance(channel, discord.TextChannel):
            raise CourseManagerError(
                ErrorCode.CATEGORY_MISMATCH, "course mapping must target a text channel"
            )
        allowed: Sequence[str]
        if status == "active":
            allowed = self.settings.active_category_ids
        elif status == "archived":
            allowed = self.settings.archive_category_ids
        else:
            raise CourseManagerError(ErrorCode.CATEGORY_MISMATCH, "unsupported course status")
        if not allowed:
            raise CourseManagerError(
                ErrorCode.CATEGORY_MISMATCH,
                "approved course category IDs are not configured",
            )
        if channel.category_id is None or str(channel.category_id) not in allowed:
            raise CourseManagerError(
                ErrorCode.CATEGORY_MISMATCH,
                "channel is not in an approved course category",
            )
        return channel
