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
    "COURSE_MANAGER_BOT_ADMIN_CHANNEL_ID": "123456789012345683",
    "COURSE_MANAGER_COURSE_REQUESTS_CHANNEL_ID": "123456789012345684",
}


def test_settings_enable_automatic_course_lifecycle() -> None:
    configured = BASE | {
        "COURSE_MANAGER_DAILY_REQUEST_LIMIT": "4",
        "COURSE_MANAGER_REQUEST_THRESHOLD": "3",
        "COURSE_MANAGER_CREATION_CEILING": "475",
        "COURSE_MANAGER_CAPACITY_WARNING": "420",
        "COURSE_MANAGER_REQUEST_CHANNEL_REQUIRED": "false",
    }
    settings = Settings.model_validate(configured)
    assert settings.mutations_enabled is True
    assert settings.current_term is None
    assert settings.daily_request_limit == 4
    assert settings.request_threshold == 3
    assert settings.creation_ceiling == 475
    assert settings.capacity_warning == 420
    assert settings.request_channel_required is False


def test_placeholder_ids_are_rejected() -> None:
    invalid = BASE | {"COURSE_MANAGER_GUILD_ID": "<GUILD_ID>"}
    with pytest.raises(ValidationError):
        Settings.model_validate(invalid)


def test_term_requires_an_end_date() -> None:
    invalid = BASE | {"COURSE_MANAGER_CURRENT_TERM": "2027-spring"}
    with pytest.raises(ValidationError):
        Settings.model_validate(invalid)


def test_capacity_warning_cannot_exceed_creation_ceiling() -> None:
    invalid = BASE | {
        "COURSE_MANAGER_CREATION_CEILING": "400",
        "COURSE_MANAGER_CAPACITY_WARNING": "401",
    }
    with pytest.raises(ValidationError):
        Settings.model_validate(invalid)
