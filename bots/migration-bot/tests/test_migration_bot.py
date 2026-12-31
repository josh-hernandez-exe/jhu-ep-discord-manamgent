from __future__ import annotations

import discord
from migration.manifest import load_manifest

from migration_bot.bot import content_hash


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
