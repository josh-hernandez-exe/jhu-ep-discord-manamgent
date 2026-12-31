"""Narrow Discord API adapter."""

from __future__ import annotations

from collections.abc import Sequence

import discord

from .catalog import Course, course_channel_slug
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

    def _category(
        self, guild: discord.Guild, category_ids: Sequence[str], *, needs_room: bool
    ) -> discord.CategoryChannel:
        if not category_ids:
            raise CourseManagerError(
                ErrorCode.CATEGORY_MISMATCH, "no approved course categories are configured"
            )
        categories = [guild.get_channel(int(category_id)) for category_id in category_ids]
        valid = [
            category for category in categories if isinstance(category, discord.CategoryChannel)
        ]
        if len(valid) != len(category_ids):
            raise CourseManagerError(
                ErrorCode.CATEGORY_MISMATCH, "an approved course category is missing"
            )
        if needs_room:
            valid = [category for category in valid if len(category.channels) < 50]
            if not valid:
                raise CourseManagerError(
                    ErrorCode.CATEGORY_MISMATCH,
                    "all approved course categories contain 50 channels",
                )
        return valid[0]

    def _check_creation_capacity(self, guild: discord.Guild) -> None:
        total = len(guild.channels)
        projected = total + 1
        if total >= self.settings.capacity_warning:
            log_context = f"guild has {total} channels; projected total is {projected}"
            if projected > self.settings.creation_ceiling:
                raise CourseManagerError(
                    ErrorCode.CAPACITY_FULL,
                    f"{log_context}; configured creation ceiling is "
                    f"{self.settings.creation_ceiling}",
                )
        if projected > 500:
            raise CourseManagerError(
                ErrorCode.CAPACITY_FULL, "Discord's 500-channel limit would be exceeded"
            )

    async def create_course_channel(
        self, guild: discord.Guild, course: Course, operation_id: str
    ) -> discord.TextChannel:
        """Create a hidden channel, then move and sync it into an active category."""
        if not self.settings.mutations_enabled:
            raise CourseManagerError(
                ErrorCode.MUTATIONS_DISABLED,
                "course creation is disabled by deployment policy",
            )
        self._check_creation_capacity(guild)
        destination = self._category(guild, self.settings.active_category_ids, needs_room=True)
        marker = f"operation:{operation_id}"
        matching = [
            channel for channel in guild.text_channels if channel.topic and marker in channel.topic
        ]
        if len(matching) > 1:
            raise CourseManagerError(
                ErrorCode.NEEDS_REPAIR,
                "multiple channels carry the same course operation marker",
            )
        channel = matching[0] if matching else None
        if channel is None:
            channel = await guild.create_text_channel(
                course_channel_slug(course),
                topic=(f"{course.code} · {course.title} · Program: {course.program} · {marker}"),
                overwrites={
                    guild.default_role: discord.PermissionOverwrite(
                        view_channel=False,
                        send_messages=False,
                    )
                },
                reason=f"Course Manager create {course.code} operation {operation_id}",
            )
        await channel.edit(
            topic=(f"{course.code} · {course.title} · Program: {course.program} · {marker}")
        )
        await channel.edit(
            category=destination,
            sync_permissions=True,
            reason=f"Course Manager sync {course.code} operation {operation_id}",
        )
        observed = guild.get_channel(channel.id)
        if not isinstance(observed, discord.TextChannel):
            raise CourseManagerError(
                ErrorCode.NEEDS_REPAIR, "created course channel could not be fetched"
            )
        if observed.category_id != destination.id:
            raise CourseManagerError(
                ErrorCode.NEEDS_REPAIR,
                "created course channel did not move to the approved category",
            )
        return observed

    async def move_course_channel(
        self,
        guild: discord.Guild,
        channel_id: str,
        target: str,
        operation_id: str,
    ) -> discord.TextChannel:
        """Restore/archive one existing course channel without changing its ID."""
        if not self.settings.mutations_enabled:
            raise CourseManagerError(
                ErrorCode.MUTATIONS_DISABLED,
                "course lifecycle mutation is disabled by deployment policy",
            )
        channel = guild.get_channel(int(channel_id))
        if not isinstance(channel, discord.TextChannel):
            raise CourseManagerError(
                ErrorCode.CHANNEL_MISSING, "managed course channel is unavailable"
            )
        if target == "active":
            category_ids = self.settings.active_category_ids
        elif target == "archived":
            category_ids = self.settings.archive_category_ids
        else:
            raise CourseManagerError(ErrorCode.UNSUPPORTED, "unsupported lifecycle target")
        destination = self._category(guild, category_ids, needs_room=True)
        if target == "archived":
            everyone = destination.overwrites_for(guild.default_role)
            archive_role = guild.get_role(int(self.settings.archive_access_role_id))
            if everyone.view_channel is not False or everyone.send_messages is not False:
                raise CourseManagerError(
                    ErrorCode.NEEDS_REPAIR,
                    "archive category does not deny @everyone view/send permissions",
                )
            if archive_role is None:
                raise CourseManagerError(
                    ErrorCode.NEEDS_REPAIR, "configured Archive Access role is missing"
                )
            archive_overwrite = destination.overwrites_for(archive_role)
            if (
                archive_overwrite.view_channel is not True
                or archive_overwrite.read_message_history is not True
                or archive_overwrite.send_messages is True
            ):
                raise CourseManagerError(
                    ErrorCode.NEEDS_REPAIR,
                    "archive category does not grant read-only Archive Access",
                )
        await channel.edit(
            category=destination,
            sync_permissions=True,
            reason=f"Course Manager {target} operation {operation_id}",
        )
        observed = guild.get_channel(channel.id)
        if not isinstance(observed, discord.TextChannel) or observed.category_id != destination.id:
            raise CourseManagerError(
                ErrorCode.NEEDS_REPAIR,
                f"course channel did not move to the approved {target} category",
            )
        return observed

    async def post_course_lifecycle_notice(self, channel: discord.TextChannel, text: str) -> str:
        """Post a no-mention lifecycle notice or fail closed for operator repair."""
        message = await channel.send(
            content=text,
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
