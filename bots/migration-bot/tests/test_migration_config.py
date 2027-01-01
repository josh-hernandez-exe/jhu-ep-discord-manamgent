from __future__ import annotations

import pytest
from pydantic import ValidationError

from migration_bot.config import Settings

BASE = {
    "DISCORD_TOKEN": "test-token",
    "MIGRATION_BOT_GUILD_ID": "123456789012345678",
    "MIGRATION_BOT_ADMIN_ROLE_ID": "123456789012345679",
    "MIGRATION_BOT_MODERATOR_ROLE_ID": "123456789012345680",
    "MIGRATION_BOT_ADMIN_CHANNEL_ID": "123456789012345681",
    "MIGRATION_BOT_DESTINATION_CHANNELS": (
        "systems-engineering=123456789012345682,computer-science=123456789012345683"
    ),
}


def test_settings_parse_destination_channel_allowlist() -> None:
    settings = Settings.model_validate(BASE)

    assert settings.mutations_enabled is False
    assert settings.destinations() == {
        "systems-engineering": "123456789012345682",
        "computer-science": "123456789012345683",
    }


def test_settings_accept_two_character_program_alias() -> None:
    configured = BASE | {"MIGRATION_BOT_DESTINATION_CHANNELS": "ai=123456789012345682"}
    settings = Settings.model_validate(configured)
    assert settings.destinations() == {"ai": "123456789012345682"}


def test_settings_reject_duplicate_destination_aliases() -> None:
    invalid = BASE | {
        "MIGRATION_BOT_DESTINATION_CHANNELS": (
            "systems=123456789012345682,systems=123456789012345683"
        )
    }

    with pytest.raises(ValidationError):
        Settings.model_validate(invalid)


def test_settings_reject_blank_discord_token() -> None:
    with pytest.raises(ValidationError):
        Settings.model_validate(BASE | {"DISCORD_TOKEN": ""})
