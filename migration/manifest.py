"""Manifest loading and validation."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


class ManifestError(ValueError):
    """Raised when a migration manifest is unsafe or invalid."""


_TOP_LEVEL_FIELDS = {
    "schema_version",
    "community_name",
    "destinations",
    "source_allowlist",
    "entries",
}
_ENTRY_FIELDS = {
    "id",
    "kind",
    "audience",
    "destination",
    "title",
    "keywords",
    "summary",
    "official_sources",
    "legacy_link",
    "rights",
    "reviewed_by",
    "reviewed_on",
    "state",
}
_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_PLACEHOLDER_PATTERN = re.compile(r"<[A-Z0-9_ -]+>")
_MENTION_PATTERN = re.compile(r"(?:@everyone|@here|<@!?\d+>|<@&\d+>)", re.IGNORECASE)
_PRIVATE_DESTINATION_PATTERN = re.compile(
    r"(?:^|[-_])(admin|bot|mod|private|staff)(?:$|[-_])",
    re.IGNORECASE,
)


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Load and validate a migration manifest."""
    manifest_path = Path(path)
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ManifestError(f"manifest not found: {manifest_path}") from exc
    except json.JSONDecodeError as exc:
        raise ManifestError(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    validate_manifest(data)
    return data


def validate_manifest(data: object) -> None:
    """Validate a deliberately prepared manifest without making network calls."""
    if not isinstance(data, dict):
        raise ManifestError("manifest must be a JSON object")
    _require_exact_fields(data, _TOP_LEVEL_FIELDS, "manifest")

    if data["schema_version"] != 1:
        raise ManifestError("schema_version must be 1")
    community_name = _require_nonempty_text(data["community_name"], "community_name")
    if len(community_name) > 100:
        raise ManifestError("community_name must be at most 100 characters")

    destinations = data["destinations"]
    if not isinstance(destinations, list) or not destinations:
        raise ManifestError("destinations must be a non-empty list")
    if len(destinations) != len(set(destinations)):
        raise ManifestError("destinations contains duplicates")
    destination_set: set[str] = set()
    for destination in destinations:
        destination_text = _require_nonempty_text(
            destination, "destination allowlist entry"
        )
        if _PRIVATE_DESTINATION_PATTERN.search(destination_text):
            raise ManifestError(f"private destination is not publishable: {destination_text}")
        destination_set.add(destination_text)

    allowlist = data["source_allowlist"]
    if not isinstance(allowlist, list) or not allowlist:
        raise ManifestError("source_allowlist must be a non-empty list")
    normalized_allowlist: list[str] = []
    for prefix in allowlist:
        text = _require_nonempty_text(prefix, "source allowlist entry")
        _require_https_url(text, "source allowlist entry")
        normalized_allowlist.append(text.rstrip("/"))

    entries = data["entries"]
    if not isinstance(entries, list):
        raise ManifestError("entries must be a list")
    seen_ids: set[str] = set()
    for index, entry in enumerate(entries):
        location = f"entries[{index}]"
        if not isinstance(entry, dict):
            raise ManifestError(f"{location} must be an object")
        _require_exact_fields(entry, _ENTRY_FIELDS, location)
        entry_id = _require_nonempty_text(entry["id"], f"{location}.id")
        if not _ID_PATTERN.fullmatch(entry_id):
            raise ManifestError(f"{location}.id must be a lowercase stable slug")
        if entry_id in seen_ids:
            raise ManifestError(f"duplicate entry id: {entry_id}")
        seen_ids.add(entry_id)
        _validate_entry(
            entry,
            location,
            destination_set,
            normalized_allowlist,
        )


def _validate_entry(
    entry: dict[str, Any],
    location: str,
    destinations: set[str],
    allowlist: list[str],
) -> None:
    if entry["kind"] not in {
        "resource",
        "directory",
        "course-guide",
        "conversation-guide",
    }:
        raise ManifestError(f"{location}.kind is unsupported")
    if entry["audience"] != "public":
        raise ManifestError(f"{location}.audience must be public")
    destination = _require_nonempty_text(entry["destination"], f"{location}.destination")
    if destination not in destinations:
        raise ManifestError(f"{location}.destination is not allowlisted")
    if _PRIVATE_DESTINATION_PATTERN.search(destination):
        raise ManifestError(f"{location}.destination is private")

    title = _require_nonempty_text(entry["title"], f"{location}.title")
    summary = _require_nonempty_text(entry["summary"], f"{location}.summary")
    if len(title) > 120:
        raise ManifestError(f"{location}.title must be at most 120 characters")
    if len(summary) > 1600:
        raise ManifestError(f"{location}.summary must be at most 1600 characters")
    _reject_mentions_and_placeholders(title, f"{location}.title")
    _reject_mentions_and_placeholders(summary, f"{location}.summary")

    keywords = entry["keywords"]
    if not isinstance(keywords, list) or not keywords or len(keywords) > 12:
        raise ManifestError(f"{location}.keywords must contain 1-12 values")
    cleaned_keywords = [
        _require_nonempty_text(keyword, f"{location}.keywords item")
        for keyword in keywords
    ]
    if len(cleaned_keywords) != len(set(cleaned_keywords)):
        raise ManifestError(f"{location}.keywords contains duplicates")
    for keyword in cleaned_keywords:
        _reject_mentions_and_placeholders(keyword, f"{location}.keywords item")

    official_sources = entry["official_sources"]
    if not isinstance(official_sources, list) or not official_sources:
        raise ManifestError(f"{location}.official_sources must be non-empty")
    for source in official_sources:
        text = _require_nonempty_text(source, f"{location}.official_sources item")
        _require_allowed_url(text, allowlist, f"{location}.official_sources item")

    legacy_link = entry["legacy_link"]
    if legacy_link is not None:
        legacy_text = _require_nonempty_text(legacy_link, f"{location}.legacy_link")
        _require_allowed_url(legacy_text, allowlist, f"{location}.legacy_link")

    if entry["rights"] not in {"newly-written", "author-permission", "official-link"}:
        raise ManifestError(f"{location}.rights is unsupported")
    if entry["state"] not in {"draft", "approved", "withdrawn"}:
        raise ManifestError(f"{location}.state is unsupported")

    reviewed_by = entry["reviewed_by"]
    reviewed_on = entry["reviewed_on"]
    if entry["state"] == "approved":
        _require_nonempty_text(reviewed_by, f"{location}.reviewed_by")
        reviewed_date = _require_nonempty_text(reviewed_on, f"{location}.reviewed_on")
        _require_calendar_date(reviewed_date, f"{location}.reviewed_on")
    elif reviewed_by is not None or reviewed_on is not None:
        if reviewed_by is not None:
            _require_nonempty_text(reviewed_by, f"{location}.reviewed_by")
        if reviewed_on is not None:
            review_date = _require_nonempty_text(
                reviewed_on, f"{location}.reviewed_on"
            )
            _require_calendar_date(review_date, f"{location}.reviewed_on")

    if entry["state"] == "approved" and entry["rights"] == "author-permission":
        if legacy_link is None:
            raise ManifestError(
                f"{location}: author-permission entries require a legacy_link"
            )
    if entry["kind"] == "conversation-guide" and legacy_link is None:
        raise ManifestError(f"{location}: conversation-guide entries require a legacy_link")
    if entry["state"] == "approved":
        format_public_entry(entry)


def format_public_entry(entry: dict[str, Any]) -> str:
    """Render one approved entry as a Discord-safe text post."""
    lines = [
        "Migration resource - newly written, not imported chat history.",
        f"Reviewed: {entry['reviewed_on']} by the moderation team.",
        "",
        entry["title"],
        entry["summary"],
        "",
        "Official sources:",
        *(entry["official_sources"]),
    ]
    if entry["kind"] == "conversation-guide":
        lines.extend(
            [
                "",
                f"Search keywords: {', '.join(entry['keywords'])}",
            ]
        )
    if entry["legacy_link"]:
        lines.extend(
            [
                "",
                f"Earlier community discussion: {entry['legacy_link']}",
                "That link requires legacy-server membership and the original channel access.",
            ]
        )
    lines.extend(
        [
            "",
            "Corrections or removal requests: contact a moderator.",
        ]
    )
    rendered = "\n".join(lines)
    if len(rendered) > 2000:
        raise ManifestError(
            f"entry {entry['id']} renders to {len(rendered)} characters; maximum is 2000"
        )
    return rendered


def _require_exact_fields(
    value: dict[str, Any], expected: set[str], location: str
) -> None:
    actual = set(value)
    unknown = sorted(actual - expected)
    missing = sorted(expected - actual)
    if unknown:
        raise ManifestError(f"{location} has unknown fields: {', '.join(unknown)}")
    if missing:
        raise ManifestError(f"{location} is missing fields: {', '.join(missing)}")


def _require_nonempty_text(value: object, location: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f"{location} must be a non-empty string")
    return value.strip()


def _require_https_url(value: str, location: str) -> None:
    if any(character.isspace() or ord(character) < 32 for character in value):
        raise ManifestError(f"{location} must not contain whitespace or controls")
    _reject_mentions_and_placeholders(value, location)
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ManifestError(f"{location} must be an HTTPS URL without credentials")


def _require_allowed_url(value: str, allowlist: list[str], location: str) -> None:
    _require_https_url(value, location)
    if not any(value == prefix or value.startswith(prefix + "/") for prefix in allowlist):
        raise ManifestError(f"{location} URL is outside source_allowlist")


def _reject_mentions_and_placeholders(value: str, location: str) -> None:
    if _PLACEHOLDER_PATTERN.search(value):
        raise ManifestError(f"{location} contains an unresolved placeholder")
    if _MENTION_PATTERN.search(value):
        raise ManifestError(f"{location} contains an unsafe mention")


def _require_calendar_date(value: str, location: str) -> None:
    if not _DATE_PATTERN.fullmatch(value):
        raise ManifestError(f"{location} must be YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ManifestError(f"{location} must be a real calendar date") from exc
