"""Destination-only Discord API adapter."""

from __future__ import annotations

import discord

from .config import Settings
from .errors import ErrorCode, MigrationBotError


class DiscordAdapter:
    """Only module that performs Discord mutations."""

    def __init__(self, bot: discord.Client, settings: Settings) -> None:
        self.bot = bot
        self.settings = settings

    def configured_guild(self) -> discord.Guild:
        guild = self.bot.get_guild(int(self.settings.guild_id))
        if guild is None:
            raise MigrationBotError(
                ErrorCode.WRONG_GUILD, "configured destination guild is unavailable"
            )
        return guild

    async def destination_channel(self, channel_id: str) -> discord.TextChannel:
        guild = self.configured_guild()
        found = guild.get_channel(int(channel_id))
        if found is None:
            fetched = await guild.fetch_channel(int(channel_id))
            if not isinstance(fetched, discord.TextChannel) or fetched.guild.id != guild.id:
                raise MigrationBotError(
                    ErrorCode.CHANNEL_MISSING,
                    "configured destination channel is unavailable",
                )
            return fetched
        if not isinstance(found, discord.TextChannel) or found.guild.id != guild.id:
            raise MigrationBotError(
                ErrorCode.CHANNEL_MISSING,
                "configured destination channel is unavailable",
            )
        return found

    async def publish(self, *, channel_id: str, content: str, message_id: str | None) -> str:
        channel = await self.destination_channel(channel_id)
        if not self.settings.mutations_enabled:
            raise MigrationBotError(
                ErrorCode.MUTATIONS_DISABLED,
                "publication mutations are disabled by deployment policy",
            )
        message: discord.Message
        if message_id is None:
            existing = None
            if self.bot.user is not None:
                async for candidate in channel.history(limit=100):
                    if candidate.author.id == self.bot.user.id and candidate.content == content:
                        existing = candidate
                        break
            message = existing or await channel.send(
                content=content, allowed_mentions=discord.AllowedMentions.none()
            )
        else:
            partial = channel.get_partial_message(int(message_id))
            message = await partial.fetch()
            if self.bot.user is None or message.author.id != self.bot.user.id:
                raise MigrationBotError(
                    ErrorCode.NEEDS_REPAIR,
                    "stored message was not authored by the Migration Bot",
                )
            message = await message.edit(
                content=content,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        if message.channel.id != channel.id or message.content != content:
            raise MigrationBotError(
                ErrorCode.NEEDS_REPAIR,
                "published guide could not be verified in the destination channel",
            )
        return str(message.id)
