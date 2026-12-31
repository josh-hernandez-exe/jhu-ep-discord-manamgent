from __future__ import annotations

from collections.abc import AsyncIterator
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord
import pytest

from migration_bot.adapter import DiscordAdapter
from migration_bot.config import Settings

BASE = {
    "DISCORD_TOKEN": "test-token",
    "MIGRATION_BOT_GUILD_ID": "123456789012345678",
    "MIGRATION_BOT_ADMIN_ROLE_ID": "123456789012345679",
    "MIGRATION_BOT_MODERATOR_ROLE_ID": "123456789012345680",
    "MIGRATION_BOT_ADMIN_CHANNEL_ID": "123456789012345681",
    "MIGRATION_BOT_DESTINATION_CHANNELS": "program-history=123456789012345682",
    "MIGRATION_BOT_MUTATIONS_ENABLED": "true",
}


@pytest.mark.asyncio
async def test_publish_recovers_matching_message_before_sending_duplicate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings.model_validate(BASE)
    bot = Mock(spec=discord.Client)
    bot.user = SimpleNamespace(id=900)
    adapter = DiscordAdapter(bot, settings)
    channel = Mock(spec=discord.TextChannel)
    channel.id = int("123456789012345682")
    message = Mock(spec=discord.Message)
    message.author = SimpleNamespace(id=900)
    message.content = "approved guide"
    message.channel = SimpleNamespace(id=int("123456789012345682"))
    message.id = 901

    async def history(*, limit: int) -> AsyncIterator[Mock]:
        del limit
        yield message

    channel.history.side_effect = history
    channel.send = AsyncMock()
    monkeypatch.setattr(adapter, "destination_channel", AsyncMock(return_value=channel))

    message_id = await adapter.publish(
        channel_id="123456789012345682",
        content="approved guide",
        message_id=None,
    )

    assert message_id == "901"
    channel.send.assert_not_awaited()
