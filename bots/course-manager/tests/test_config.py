from __future__ import annotations

import pytest
from pydantic import ValidationError

from course_manager.config import Settings

BASE = {
    "DISCORD_TOKEN": "test-token",
    "COURSE_MANAGER_GUILD_ID": "123456789012345678",
    "COURSE_MANAGER_ADMIN_ROLE_ID": "123456789012345679",
    "COURSE_MANAGER_MODERATOR_ROLE_ID": "123456789012345680",
    "COURSE_MANAGER_ARCHIVE_ACCESS_ROLE_ID": "123456789012345681",
    "COURSE_MANAGER_MOD_QUEUE_CHANNEL_ID": "123456789012345682",
    "COURSE_MANAGER_BOT_ADMIN_CHANNEL_ID": "123456789012345683",
}


def test_settings_keep_mutation_capability_disabled() -> None:
    settings = Settings.model_validate(BASE)
    assert settings.mutations_enabled is False
    assert settings.current_term is None


def test_placeholder_ids_are_rejected() -> None:
    invalid = BASE | {"COURSE_MANAGER_GUILD_ID": "<GUILD_ID>"}
    with pytest.raises(ValidationError):
        Settings.model_validate(invalid)
