"""Build the reviewed Course Manager CSV from a public EP browser export."""

from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

HEADERS = [
    "code",
    "title",
    "program",
    "source_url",
    "verified_on",
    "next_offered",
]
CODE_PATTERN = re.compile(r"^\d{3}\.\d{3}$")
TERM_PATTERN = re.compile(r"^(Spring|Summer|Fall|Intersession) \d{4}")


class CatalogBuildError(ValueError):
    """Raised when an operator-provided public export is unsafe or incomplete."""


def _text(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise CatalogBuildError(f"{field} must be a string")
    cleaned = value.strip()
    if not cleaned:
        raise CatalogBuildError(f"{field} must not be empty")
    return cleaned


def _next_offered(value: object) -> str:
    text = _text(value, "next_offered")
    match = TERM_PATTERN.match(text)
    if match:
        return match.group(0)
    if text == "TBD":
        return text
    raise CatalogBuildError(f"unsupported next_offered value: {text}")


def build_rows(source: Path, verified_on: date) -> list[dict[str, str]]:
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CatalogBuildError(f"export not found: {source}") from exc
    except json.JSONDecodeError as exc:
        raise CatalogBuildError(f"invalid JSON export: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise CatalogBuildError("export must be a non-empty JSON array")

    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, raw in enumerate(data):
        location = f"records[{index}]"
        if not isinstance(raw, dict):
            raise CatalogBuildError(f"{location} must be an object")
        code = _text(raw.get("code"), f"{location}.code")
        if not CODE_PATTERN.fullmatch(code):
            raise CatalogBuildError(f"{location}.code is not canonical")
        if code in seen:
            raise CatalogBuildError(f"duplicate course code: {code}")
        seen.add(code)

        source_url = _text(raw.get("source_url"), f"{location}.source_url")
        parsed = urlparse(source_url)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "ep.jhu.edu"
            or not parsed.path.startswith("/courses/")
            or parsed.username
            or parsed.password
        ):
            raise CatalogBuildError(f"{location}.source_url is not an EP course page")

        program = _text(raw.get("program"), f"{location}.program")
        if program == "TBD":
            program = "Other"
        rows.append(
            {
                "code": code,
                "title": _text(raw.get("title"), f"{location}.title"),
                "program": program,
                "source_url": source_url,
                "verified_on": verified_on.isoformat(),
                "next_offered": _next_offered(raw.get("next_offered")),
            }
        )
    return sorted(rows, key=lambda row: row["code"])


def write_catalog(rows: list[dict[str, str]], destination: Path) -> None:
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with temporary.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=HEADERS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build catalog.csv from a manually reviewed public EP JSON export."
    )
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, default=Path("bots/course-manager/catalog.csv"))
    parser.add_argument("--verified-on", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    rows = build_rows(args.source, args.verified_on)
    write_catalog(rows, args.out)
    print(f"wrote {len(rows)} public courses to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
