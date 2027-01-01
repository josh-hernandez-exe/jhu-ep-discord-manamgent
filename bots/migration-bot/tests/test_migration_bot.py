from __future__ import annotations

from unittest.mock import Mock

import discord
import pytest
from migration.manifest import load_manifest

from migration_bot.bot import MigrationCog, content_hash
from migration_bot.config import Settings
from migration_bot.errors import MigrationBotError
from migration_bot.storage import Storage

BASE = {
    "DISCORD_TOKEN": "test-token",
    "MIGRATION_BOT_GUILD_ID": "123456789012345678",
    "MIGRATION_BOT_ADMIN_ROLE_ID": "123456789012345679",
    "MIGRATION_BOT_MODERATOR_ROLE_ID": "123456789012345680",
    "MIGRATION_BOT_ADMIN_CHANNEL_ID": "123456789012345681",
    "MIGRATION_BOT_DESTINATION_CHANNELS": "program-history=123456789012345682",
}


def test_content_hash_is_stable_and_destination_sensitive() -> None:
    manifest = load_manifest("migration/examples/conversation-demo.json")
    entry = manifest["entries"][0]
    rendered = "approved public guide"

    first = content_hash(entry, rendered, "123456789012345678")
    same = content_hash(entry, rendered, "123456789012345678")
    moved = content_hash(entry, rendered, "123456789012345679")

    assert first == same
    assert first != moved
    assert discord.Intents.none().message_content is False


def test_only_admin_moderator_in_bot_admin_can_operate() -> None:
    settings = Settings.model_validate(BASE)
    bot = discord.Client(intents=discord.Intents.none())
    cog = MigrationCog(
        bot,
        settings,
        Mock(spec=Storage),
        load_manifest("migration/examples/conversation-demo.json"),
    )
    guild = Mock(spec=discord.Guild)
    guild.id = int(settings.guild_id)
    channel = Mock()
    channel.id = int(settings.bot_admin_channel_id)
    channel.parent_id = None
    member = Mock(spec=discord.Member)
    member.bot = False
    member.pending = False
    member.is_timed_out.return_value = False
    member.guild_permissions = Mock()
    member.guild_permissions.administrator = False
    role = Mock()
    role.id = int(settings.moderator_role_id)
    member.roles = [role]
    interaction = Mock(spec=discord.Interaction)
    interaction.guild = guild
    interaction.user = member
    interaction.channel = channel

    assert cog.require_operator(interaction)[0] is member

    role.id = 123456789012345685
    with pytest.raises(MigrationBotError):
        cog.require_operator(interaction)
