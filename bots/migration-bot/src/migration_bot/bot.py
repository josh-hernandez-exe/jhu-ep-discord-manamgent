"""Discord application command entry point for migration publishing."""

from __future__ import annotations

import hashlib
import json
import logging
import sys
from typing import Any, cast

import discord
from discord import app_commands
from discord.ext import tasks
from migration.manifest import ManifestError, format_public_entry, load_manifest

from .adapter import DiscordAdapter
from .config import Settings, get_settings
from .errors import ErrorCode, MigrationBotError
from .storage import Storage

log = logging.getLogger("migration_bot")


def content_hash(entry: dict[str, Any], rendered: str, destination_id: str) -> str:
    payload = {
        "entry": entry,
        "rendered": rendered,
        "destination_channel_id": destination_id,
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _is_mod(member: discord.Member, settings: Settings) -> bool:
    allowed = {int(settings.admin_role_id), int(settings.moderator_role_id)}
    return member.guild_permissions.administrator or any(
        role.id in allowed for role in member.roles
    )


class MigrationGroup(app_commands.Group):
    def __init__(self, cog: MigrationCog) -> None:
        super().__init__(
            name="migration", description="Review and publish approved migration guides"
        )
        self.cog = cog

    @app_commands.command(name="preview", description="Preview one approved guide")
    @app_commands.describe(entry_id="Stable manifest entry ID")
    async def preview(self, interaction: discord.Interaction, entry_id: str) -> None:
        try:
            self.cog.require_operator(interaction)
            entry = self.cog.entry(entry_id)
            self.cog.require_approved(entry)
            await interaction.response.send_message(
                format_public_entry(entry),
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (ManifestError, MigrationBotError) as exc:
            await self.cog.reply_error(interaction, exc)

    @app_commands.command(name="publish", description="Publish or update one approved guide")
    @app_commands.describe(entry_id="Stable manifest entry ID")
    async def publish(self, interaction: discord.Interaction, entry_id: str) -> None:
        try:
            member, _ = self.cog.require_operator(interaction)
            entry = self.cog.entry(entry_id)
            self.cog.require_approved(entry)
            channel_id = self.cog.destination(entry["destination"])
            rendered = format_public_entry(entry)
            digest = content_hash(entry, rendered, channel_id)
            await interaction.response.defer(ephemeral=True, thinking=True)
            claim = await self.cog.storage.claim_publication(
                guild_id=self.cog.settings.guild_id,
                entry_id=entry["id"],
                content_hash=digest,
                destination_alias=entry["destination"],
                channel_id=channel_id,
                operator_id=str(member.id),
            )
            if not claim.should_publish:
                await interaction.followup.send(
                    f"{entry_id} is already published in its current form. Operation {claim.id}.",
                    ephemeral=True,
                )
                return
            try:
                message_id = await self.cog.adapter.publish(
                    channel_id=channel_id,
                    content=rendered,
                    message_id=claim.message_id,
                )
            except (MigrationBotError, discord.HTTPException) as exc:
                await self.cog.storage.finish_publication(
                    claim.id, succeeded=False, detail=str(exc)
                )
                raise MigrationBotError(
                    ErrorCode.NEEDS_REPAIR,
                    f"publication {claim.id} needs repair: {exc}",
                ) from exc
            await self.cog.storage.finish_publication(
                claim.id, succeeded=True, message_id=message_id
            )
            await interaction.followup.send(
                f"Published {entry_id}: "
                f"https://discord.com/channels/{self.cog.settings.guild_id}/"
                f"{channel_id}/{message_id}. Operation {claim.id}.",
                ephemeral=True,
            )
        except (ManifestError, MigrationBotError) as exc:
            await self.cog.reply_error(interaction, exc)

    @app_commands.command(name="status", description="Show one durable publication")
    @app_commands.describe(entry_id="Stable manifest entry ID")
    async def status(self, interaction: discord.Interaction, entry_id: str) -> None:
        try:
            self.cog.require_operator(interaction)
            self.cog.entry(entry_id)
            record = await self.cog.storage.publication(self.cog.settings.guild_id, entry_id)
            if record is None:
                raise MigrationBotError(ErrorCode.NEEDS_REPAIR, "entry has not been published")
            detail = (
                f"Entry: {record.entry_id}\n"
                f"State: {record.state}\n"
                f"Destination: {record.destination_alias} ({record.channel_id})\n"
                f"Message: {record.message_id or '-'}\n"
                f"Updated: {record.updated_at}\n"
                f"Operation: {record.id}\n"
                f"Next: {record.detail or '-'}"
            )
            await interaction.response.send_message(
                detail,
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (ManifestError, MigrationBotError) as exc:
            await self.cog.reply_error(interaction, exc)

    @app_commands.command(name="withdraw", description="Withdraw a published guide")
    @app_commands.describe(entry_id="Stable manifest entry ID")
    async def withdraw(self, interaction: discord.Interaction, entry_id: str) -> None:
        try:
            member, _ = self.cog.require_operator(interaction)
            entry = self.cog.entry(entry_id)
            if entry["state"] != "withdrawn":
                raise MigrationBotError(
                    ErrorCode.ENTRY_NOT_WITHDRAWN,
                    "only manifest entries marked withdrawn can be withdrawn",
                )
            existing = await self.cog.storage.publication(self.cog.settings.guild_id, entry_id)
            if existing is None or existing.message_id is None:
                raise MigrationBotError(
                    ErrorCode.NEEDS_REPAIR,
                    "entry has no published bot message to withdraw",
                )
            channel_id = self.cog.destination(entry["destination"])
            content = (
                f"Migration guide withdrawn.\n"
                f"Migration guide ID: {entry_id}\n"
                "Contact a moderator for correction or removal details."
            )
            digest = content_hash(entry, content, channel_id)
            await interaction.response.defer(ephemeral=True, thinking=True)
            claim = await self.cog.storage.claim_publication(
                guild_id=self.cog.settings.guild_id,
                entry_id=entry_id,
                content_hash=digest,
                destination_alias=entry["destination"],
                channel_id=channel_id,
                operator_id=str(member.id),
            )
            if not claim.should_publish:
                await interaction.followup.send(
                    f"{entry_id} is already withdrawn. Operation {claim.id}.",
                    ephemeral=True,
                )
                return
            try:
                message_id = await self.cog.adapter.publish(
                    channel_id=channel_id,
                    content=content,
                    message_id=claim.message_id,
                )
            except (MigrationBotError, discord.HTTPException) as exc:
                await self.cog.storage.finish_publication(
                    claim.id, succeeded=False, detail=str(exc)
                )
                raise MigrationBotError(
                    ErrorCode.NEEDS_REPAIR,
                    f"withdrawal {claim.id} needs repair: {exc}",
                ) from exc
            await self.cog.storage.finish_publication(
                claim.id, succeeded=True, message_id=message_id
            )
            await interaction.followup.send(
                f"Withdrew {entry_id}. Operation {claim.id}.",
                ephemeral=True,
            )
        except (ManifestError, MigrationBotError) as exc:
            await self.cog.reply_error(interaction, exc)

    @preview.autocomplete("entry_id")
    @publish.autocomplete("entry_id")
    @status.autocomplete("entry_id")
    async def entry_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        del interaction
        query = current.strip().lower()
        choices = [
            app_commands.Choice(name=entry["title"][:100], value=entry["id"])
            for entry in self.cog.manifest["entries"]
            if entry["state"] == "approved"
            and (query in entry["id"].lower() or query in entry["title"].lower())
        ]
        return choices[:25]

    @withdraw.autocomplete("entry_id")
    async def withdrawn_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        del interaction
        query = current.strip().lower()
        return [
            app_commands.Choice(name=entry["title"][:100], value=entry["id"])
            for entry in self.cog.manifest["entries"]
            if entry["state"] == "withdrawn"
            and (query in entry["id"].lower() or query in entry["title"].lower())
        ][:25]


class MigrationCog:
    def __init__(
        self,
        bot: discord.Client,
        settings: Settings,
        storage: Storage,
        manifest: dict[str, Any],
    ) -> None:
        self.bot = bot
        self.settings = settings
        self.storage = storage
        self.manifest = manifest
        self.adapter = DiscordAdapter(bot, settings)

    def require_operator(
        self, interaction: discord.Interaction
    ) -> tuple[discord.Member, discord.Guild]:
        guild = interaction.guild
        member = interaction.user
        if guild is None or str(guild.id) != self.settings.guild_id:
            raise MigrationBotError(
                ErrorCode.WRONG_GUILD, "command is not enabled in this destination server"
            )
        if not isinstance(member, discord.Member) or member.bot or member.pending:
            raise MigrationBotError(
                ErrorCode.MEMBER_INELIGIBLE,
                "operator must be an accepted human member",
            )
        if not _is_mod(member, self.settings):
            raise MigrationBotError(
                ErrorCode.NOT_AUTHORIZED, "Moderator or Admin authorization is required"
            )
        if member.is_timed_out():
            raise MigrationBotError(
                ErrorCode.MEMBER_INELIGIBLE,
                "timed-out members cannot operate the Migration Bot",
            )
        channel = interaction.channel
        channel_id = getattr(channel, "id", None)
        parent_id = getattr(channel, "parent_id", None)
        expected = int(self.settings.bot_admin_channel_id)
        if channel_id != expected and parent_id != expected:
            raise MigrationBotError(
                ErrorCode.OPERATOR_CHANNEL_REQUIRED,
                "run migration operator commands in the configured #bot-admin channel",
            )
        return member, guild

    def entry(self, entry_id: str) -> dict[str, Any]:
        for entry in self.manifest["entries"]:
            if entry["id"] == entry_id:
                return cast(dict[str, Any], entry)
        raise MigrationBotError(ErrorCode.ENTRY_NOT_FOUND, "manifest entry was not found")

    def require_approved(self, entry: dict[str, Any]) -> None:
        if entry["state"] != "approved":
            raise MigrationBotError(
                ErrorCode.ENTRY_NOT_APPROVED,
                "only approved manifest entries can be published",
            )

    def destination(self, alias: str) -> str:
        channel_id = self.settings.destinations().get(alias)
        if channel_id is None:
            raise MigrationBotError(
                ErrorCode.DESTINATION_MISSING,
                f"no configured destination channel exists for {alias}",
            )
        return channel_id

    async def reply_error(
        self,
        interaction: discord.Interaction,
        error: ManifestError | MigrationBotError,
    ) -> None:
        if isinstance(error, ManifestError):
            error = MigrationBotError(ErrorCode.NEEDS_REPAIR, str(error))
        message = f"`{error.code}` - {error.message}"
        if interaction.response.is_done():
            await interaction.followup.send(
                message,
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        else:
            await interaction.response.send_message(
                message,
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )


class MigrationBot(discord.Client):
    def __init__(self, settings: Settings) -> None:
        intents = discord.Intents.none()
        intents.guilds = True
        super().__init__(intents=intents)
        self.settings = settings
        self.tree = app_commands.CommandTree(self)
        self.storage = Storage(settings.database_path)
        self.manifest = load_manifest(settings.manifest_path)

    @tasks.loop(hours=24)
    async def retention_task(self) -> None:
        await self.storage.apply_retention()

    @retention_task.before_loop
    async def before_retention_task(self) -> None:
        await self.wait_until_ready()

    async def setup_hook(self) -> None:
        await self.storage.open()
        await self.storage.apply_retention()
        self.cog = MigrationCog(self, self.settings, self.storage, self.manifest)
        self.migration_group = MigrationGroup(self.cog)
        self.tree.add_command(
            self.migration_group, guild=discord.Object(int(self.settings.guild_id))
        )
        self.retention_task.start()
        log.info("Migration Bot ready; command sync is an explicit operator action")

    async def close(self) -> None:
        self.retention_task.cancel()
        await self.storage.close()
        await super().close()

    async def sync_commands(self) -> None:
        guild = discord.Object(int(self.settings.guild_id))
        commands = await self.tree.sync(guild=guild)
        log.info("Synced %s guild commands", len(commands))


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
    )
    settings = get_settings()
    if "--check-config" in sys.argv:
        manifest = load_manifest(settings.manifest_path)
        approved = sum(entry["state"] == "approved" for entry in manifest["entries"])
        mappings = len(settings.destinations())
        print(
            "Migration Bot config is valid: "
            f"{approved} approved {'entry' if approved == 1 else 'entries'}; "
            f"{mappings} destination {'mapping' if mappings == 1 else 'mappings'}; "
            f"mutations_enabled={str(settings.mutations_enabled).lower()}"
        )
        return
    bot = MigrationBot(settings)

    @bot.event
    async def on_ready() -> None:
        assert bot.user is not None
        log.info("Logged in as %s", bot.user.id)
        if "--sync-commands" in sys.argv:
            await bot.sync_commands()

    bot.run(settings.discord_token.get_secret_value())
