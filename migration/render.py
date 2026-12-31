"""Deterministic public post rendering."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .manifest import ManifestError, format_public_entry, validate_manifest


def public_post(entry: dict[str, Any]) -> str:
    """Render one approved entry as a Discord-safe text post."""
    return format_public_entry(entry)


def render_manifest(manifest: dict[str, Any], output_dir: str | Path) -> dict[str, Any]:
    """Render approved public entries to a clean output directory."""
    validate_manifest(manifest)
    approved = sorted(
        (entry for entry in manifest["entries"] if entry["state"] == "approved"),
        key=lambda entry: entry["id"],
    )
    rendered_posts = [(entry, public_post(entry)) for entry in approved]
    output = Path(output_dir)
    if output.exists() and any(output.iterdir()):
        raise ManifestError(f"output directory is not empty: {output}")
    output.mkdir(parents=True, exist_ok=True)

    index_lines = [
        f"{manifest['community_name']} - migration resource directory",
        "",
        "These entries are newly written public resources. They are not imported "
        "chat history.",
        "",
    ]
    public_ids: list[str] = []
    for position, (entry, rendered_post) in enumerate(rendered_posts, start=1):
        filename = f"{position:03d}-{entry['id']}.txt"
        (output / filename).write_text(rendered_post, encoding="utf-8")
        index_lines.append(
            f"{position}. {entry['title']} -> {entry['destination']} -> {filename}"
        )
        public_ids.append(entry["id"])

    (output / "index.txt").write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    counts = {
        "total": len(manifest["entries"]),
        "approved": len(approved),
        "draft": sum(entry["state"] == "draft" for entry in manifest["entries"]),
        "withdrawn": sum(
            entry["state"] == "withdrawn" for entry in manifest["entries"]
        ),
        "public_entry_ids": public_ids,
    }
    (output / "coverage.private.json").write_text(
        json.dumps(counts, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return counts
