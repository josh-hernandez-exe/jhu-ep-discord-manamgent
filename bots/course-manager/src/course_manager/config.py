"""Validated runtime configuration."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _id_list(value: str | list[str] | tuple[str, ...]) -> list[str]:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(item) for item in value]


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
    mod_queue_channel_id: str = Field(validation_alias="COURSE_MANAGER_MOD_QUEUE_CHANNEL_ID")
    bot_admin_channel_id: str = Field(validation_alias="COURSE_MANAGER_BOT_ADMIN_CHANNEL_ID")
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
    mutations_enabled: bool = Field(
        default=False,
        validation_alias="COURSE_MANAGER_MUTATIONS_ENABLED",
    )
    daily_request_limit: int = Field(default=3, ge=1, le=20)
    request_threshold: int = Field(default=2, ge=1, le=10)

    @field_validator(
        "guild_id",
        "admin_role_id",
        "moderator_role_id",
        "archive_access_role_id",
        "mod_queue_channel_id",
        "bot_admin_channel_id",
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
            or season
            not in {
                "spring",
                "summer",
                "fall",
            }
        ):
            raise ValueError("term must follow YYYY-spring, YYYY-summer, or YYYY-fall")
        return text


@lru_cache
def get_settings() -> Settings:
    """Load settings once for the process."""
    return Settings()  # type: ignore[call-arg]
