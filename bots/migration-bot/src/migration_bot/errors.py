"""Typed, user-visible migration publisher failures."""

from __future__ import annotations

from enum import StrEnum


class ErrorCode(StrEnum):
    WRONG_GUILD = "WRONG_GUILD"
    MEMBER_INELIGIBLE = "MEMBER_INELIGIBLE"
    NOT_AUTHORIZED = "NOT_AUTHORIZED"
    OPERATOR_CHANNEL_REQUIRED = "OPERATOR_CHANNEL_REQUIRED"
    ENTRY_NOT_FOUND = "ENTRY_NOT_FOUND"
    ENTRY_NOT_APPROVED = "ENTRY_NOT_APPROVED"
    ENTRY_NOT_WITHDRAWN = "ENTRY_NOT_WITHDRAWN"
    DESTINATION_MISSING = "DESTINATION_MISSING"
    MUTATIONS_DISABLED = "MUTATIONS_DISABLED"
    CHANNEL_MISSING = "CHANNEL_MISSING"
    NEEDS_REPAIR = "NEEDS_REPAIR"


class MigrationBotError(Exception):
    """An explicit error that is safe to show to an operator."""

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
