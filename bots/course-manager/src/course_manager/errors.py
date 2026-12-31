"""Typed, user-visible refusal errors."""

from __future__ import annotations

from enum import StrEnum


class ErrorCode(StrEnum):
    WRONG_GUILD = "WRONG_GUILD"
    MEMBER_INELIGIBLE = "MEMBER_INELIGIBLE"
    NOT_AUTHORIZED = "NOT_AUTHORIZED"
    CATALOG_INVALID = "CATALOG_INVALID"
    COURSE_NOT_FOUND = "COURSE_NOT_FOUND"
    TERM_NOT_OPEN = "TERM_NOT_OPEN"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    CAPACITY_FULL = "CAPACITY_FULL"
    CATEGORY_MISMATCH = "CATEGORY_MISMATCH"
    CHANNEL_MISSING = "CHANNEL_MISSING"
    DUPLICATE_MAPPING = "DUPLICATE_MAPPING"
    NOTICE_UNCERTAIN = "NOTICE_UNCERTAIN"
    MUTATIONS_DISABLED = "MUTATIONS_DISABLED"
    UNSUPPORTED = "UNSUPPORTED"
    NEEDS_REPAIR = "NEEDS_REPAIR"


class CourseManagerError(Exception):
    """An explicit error that is safe to show to an operator."""

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
