from __future__ import annotations

from datetime import date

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


def test_discord_token_cannot_be_blank() -> None:
    invalid = BASE | {"DISCORD_TOKEN": ""}
    with pytest.raises(ValidationError):
        Settings.model_validate(invalid)


@pytest.mark.parametrize(
    ("term", "expected"),
    [
        ("2027-spring", date(2027, 5, 31)),
        ("2027-summer", date(2027, 8, 31)),
        ("2027-fall", date(2027, 12, 31)),
    ],
)
def test_term_uses_approximate_month_end_archive_target(term: str, expected: date) -> None:
    settings = Settings.model_validate(BASE | {"COURSE_MANAGER_CURRENT_TERM": term})
    assert settings.effective_term_end_date == expected


def test_blank_term_end_date_uses_seasonal_target() -> None:
    settings = Settings.model_validate(
        BASE
        | {
            "COURSE_MANAGER_CURRENT_TERM": "2027-spring",
            "COURSE_MANAGER_TERM_END_DATE": "",
        }
    )
    assert settings.effective_term_end_date == date(2027, 5, 31)


def test_term_end_date_requires_a_current_term() -> None:
    invalid = BASE | {"COURSE_MANAGER_TERM_END_DATE": "2027-05-31"}
    with pytest.raises(ValidationError):
        Settings.model_validate(invalid)


def test_capacity_warning_cannot_exceed_creation_ceiling() -> None:
    invalid = BASE | {
        "COURSE_MANAGER_CREATION_CEILING": "400",
        "COURSE_MANAGER_CAPACITY_WARNING": "401",
    }
    with pytest.raises(ValidationError):
        Settings.model_validate(invalid)
