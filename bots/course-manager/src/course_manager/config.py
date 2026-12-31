"""Validated runtime configuration."""

from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _id_list(value: str | list[str] | tuple[str, ...]) -> list[str]:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(item) for item in value]


def term_archive_target(term: str) -> date:
    """Return the default approximate month-end archive target for a term."""
    try:
        year_text, season = term.split("-", maxsplit=1)
        year = int(year_text)
    except (TypeError, ValueError) as exc:
        raise ValueError("term must follow YYYY-spring, YYYY-summer, or YYYY-fall") from exc
    month_day = {
        "spring": (5, 31),
        "summer": (8, 31),
        "fall": (12, 31),
    }.get(season)
    if month_day is None:
        raise ValueError("term must follow YYYY-spring, YYYY-summer, or YYYY-fall")
    return date(year, *month_day)


class Settings(BaseSettings):
    """Environment-only runtime settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    discord_token: SecretStr = Field(validation_alias="DISCORD_TOKEN")
    guild_id: str = Field(validation_alias="COURSE_MANAGER_GUILD_ID")
    admin_role_id: str = Field(validation_alias="COURSE_MANAGER_ADMIN_ROLE_ID")
    moderator_role_id: str = Field(validation_alias="COURSE_MANAGER_MODERATOR_ROLE_ID")
    archive_access_role_id: str = Field(validation_alias="COURSE_MANAGER_ARCHIVE_ACCESS_ROLE_ID")
    bot_admin_channel_id: str = Field(validation_alias="COURSE_MANAGER_BOT_ADMIN_CHANNEL_ID")
    course_requests_channel_id: str = Field(
        validation_alias="COURSE_MANAGER_COURSE_REQUESTS_CHANNEL_ID"
    )
    catalog_path: Path = Field(
        default=Path("catalog.csv"),
        validation_alias="COURSE_MANAGER_CATALOG_PATH",
    )
    database_path: Path = Field(
        default=Path("/data/course-manager.sqlite"),
        validation_alias="COURSE_MANAGER_DATABASE_PATH",
    )
    active_category_ids: Annotated[list[str], NoDecode] = Field(
        default_factory=list,
        validation_alias="COURSE_MANAGER_ACTIVE_CATEGORY_IDS",
    )
    archive_category_ids: Annotated[list[str], NoDecode] = Field(
        default_factory=list,
        validation_alias="COURSE_MANAGER_ARCHIVE_CATEGORY_IDS",
    )
    current_term: str | None = Field(
        default=None,
        validation_alias="COURSE_MANAGER_CURRENT_TERM",
    )
    term_end_date: date | None = Field(
        default=None,
        validation_alias="COURSE_MANAGER_TERM_END_DATE",
    )
    mutations_enabled: bool = Field(
        default=True,
        validation_alias="COURSE_MANAGER_MUTATIONS_ENABLED",
    )
    daily_request_limit: int = Field(
        default=3,
        ge=1,
        le=20,
        validation_alias="COURSE_MANAGER_DAILY_REQUEST_LIMIT",
    )
    request_threshold: int = Field(
        default=2,
        ge=1,
        le=10,
        validation_alias="COURSE_MANAGER_REQUEST_THRESHOLD",
    )
    creation_ceiling: int = Field(
        default=450,
        ge=1,
        le=500,
        validation_alias="COURSE_MANAGER_CREATION_CEILING",
    )
    capacity_warning: int = Field(
        default=400,
        ge=1,
        le=500,
        validation_alias="COURSE_MANAGER_CAPACITY_WARNING",
    )
    request_channel_required: bool = Field(
        default=True,
        validation_alias="COURSE_MANAGER_REQUEST_CHANNEL_REQUIRED",
    )

    @field_validator("discord_token", mode="before")
    @classmethod
    def validate_discord_token(cls, value: object) -> object:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("DISCORD_TOKEN must be populated")
        return value

    @field_validator(
        "guild_id",
        "admin_role_id",
        "moderator_role_id",
        "archive_access_role_id",
        "bot_admin_channel_id",
        "course_requests_channel_id",
    )
    @classmethod
    def validate_snowflake(cls, value: str) -> str:
        text = value.strip()
        if not text.isdecimal() or len(text) < 17:
            raise ValueError("Discord identifiers must be decimal snowflakes")
        return text

    @field_validator("active_category_ids", "archive_category_ids", mode="before")
    @classmethod
    def validate_snowflake_list(cls, value: str | list[str] | tuple[str, ...]) -> list[str]:
        values = _id_list(value)
        for item in values:
            if not item.isdecimal() or len(item) < 17:
                raise ValueError("category identifiers must be decimal snowflakes")
        return values

    @field_validator("current_term")
    @classmethod
    def validate_term(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        text = value.strip().lower()
        if not text or len(text.split("-")) != 2:
            raise ValueError("term must follow YYYY-spring, YYYY-summer, or YYYY-fall")
        year, season = text.split("-", maxsplit=1)
        if (
            not year.isdigit()
            or len(year) != 4
            or int(year) < 1
            or season
            not in {
                "spring",
                "summer",
                "fall",
            }
        ):
            raise ValueError("term must follow YYYY-spring, YYYY-summer, or YYYY-fall")
        return text

    @field_validator("term_end_date", mode="before")
    @classmethod
    def empty_term_end_date_is_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def validate_term_schedule(self) -> Settings:
        if self.term_end_date is not None and self.current_term is None:
            raise ValueError("COURSE_MANAGER_CURRENT_TERM is required with TERM_END_DATE")
        if self.capacity_warning > self.creation_ceiling:
            raise ValueError("CAPACITY_WARNING cannot exceed CREATION_CEILING")
        return self

    @property
    def effective_term_end_date(self) -> date | None:
        if self.current_term is None:
            return None
        return self.term_end_date or term_archive_target(self.current_term)


@lru_cache
def get_settings() -> Settings:
    """Load settings once for the process."""
    return Settings()  # type: ignore[call-arg]
