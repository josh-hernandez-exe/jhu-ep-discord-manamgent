"""Validated runtime configuration for the migration publisher."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_ALIAS_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")


class Settings(BaseSettings):
    """Environment-only runtime settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    discord_token: SecretStr = Field(validation_alias="DISCORD_TOKEN")
    guild_id: str = Field(validation_alias="MIGRATION_BOT_GUILD_ID")
    admin_role_id: str = Field(validation_alias="MIGRATION_BOT_ADMIN_ROLE_ID")
    moderator_role_id: str = Field(validation_alias="MIGRATION_BOT_MODERATOR_ROLE_ID")
    bot_admin_channel_id: str = Field(validation_alias="MIGRATION_BOT_ADMIN_CHANNEL_ID")
    manifest_path: Path = Field(
        default=Path("/config/approved-manifest.json"),
        validation_alias="MIGRATION_BOT_MANIFEST_PATH",
    )
    database_path: Path = Field(
        default=Path("/data/migration-bot.sqlite"),
        validation_alias="MIGRATION_BOT_DATABASE_PATH",
    )
    destination_channels: Annotated[list[str], NoDecode] = Field(
        validation_alias="MIGRATION_BOT_DESTINATION_CHANNELS"
    )
    mutations_enabled: bool = Field(
        default=False,
        validation_alias="MIGRATION_BOT_MUTATIONS_ENABLED",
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
        "bot_admin_channel_id",
    )
    @classmethod
    def validate_snowflake(cls, value: str) -> str:
        text = value.strip()
        if not text.isdecimal() or len(text) < 17:
            raise ValueError("Discord identifiers must be decimal snowflakes")
        return text

    @field_validator("destination_channels", mode="before")
    @classmethod
    def validate_destination_channels(cls, value: str | list[str] | tuple[str, ...]) -> list[str]:
        items = (
            [part.strip() for part in value.split(",") if part.strip()]
            if isinstance(value, str)
            else [str(part).strip() for part in value]
        )
        if not items:
            raise ValueError("at least one destination mapping is required")
        seen: set[str] = set()
        validated: list[str] = []
        for item in items:
            alias, separator, channel_id = item.partition("=")
            alias = alias.strip()
            channel_id = channel_id.strip()
            if (
                not separator
                or not _ALIAS_PATTERN.fullmatch(alias)
                or not channel_id.isdecimal()
                or len(channel_id) < 17
            ):
                raise ValueError("destination mappings must use alias=snowflake")
            if alias in seen:
                raise ValueError(f"duplicate destination alias: {alias}")
            seen.add(alias)
            validated.append(f"{alias}={channel_id}")
        return validated

    def destinations(self) -> dict[str, str]:
        return dict(item.split("=", maxsplit=1) for item in self.destination_channels)


@lru_cache
def get_settings() -> Settings:
    """Load settings once for the process."""
    return Settings()  # type: ignore[call-arg]
