"""Stable manifest comparison by entry ID."""

from __future__ import annotations

from typing import Any

from .manifest import validate_manifest


def diff_manifests(
    before: dict[str, Any], after: dict[str, Any]
) -> dict[str, list[str]]:
    """Report additions, edits, withdrawals, and unchanged stable IDs."""
    validate_manifest(before)
    validate_manifest(after)
    before_by_id = {entry["id"]: entry for entry in before["entries"]}
    after_by_id = {entry["id"]: entry for entry in after["entries"]}

    added = sorted(after_by_id.keys() - before_by_id.keys())
    removed = sorted(before_by_id.keys() - after_by_id.keys())
    withdrawn = sorted(
        entry_id
        for entry_id in before_by_id.keys() & after_by_id.keys()
        if before_by_id[entry_id]["state"] != "withdrawn"
        and after_by_id[entry_id]["state"] == "withdrawn"
    )
    changed = sorted(
        entry_id
        for entry_id in before_by_id.keys() & after_by_id.keys()
        if before_by_id[entry_id] != after_by_id[entry_id]
        and entry_id not in withdrawn
    )
    unchanged = sorted(
        entry_id
        for entry_id in before_by_id.keys() & after_by_id.keys()
        if before_by_id[entry_id] == after_by_id[entry_id]
    )
    return {
        "added": added,
        "changed": changed,
        "removed": removed,
        "unchanged": unchanged,
        "withdrawn": withdrawn,
    }
