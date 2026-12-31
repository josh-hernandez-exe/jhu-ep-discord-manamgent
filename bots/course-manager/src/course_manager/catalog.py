"""Catalog parsing and canonical course code handling."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


class CatalogError(ValueError):
    """Raised when catalog data is invalid."""


@dataclass(frozen=True, slots=True)
class Course:
    """One reviewed course catalogue entry."""

    code: str
    title: str
    program: str
    source_url: str
    verified_on: date
    next_offered: str = "TBD"


PROGRAM_NAMES = {
    "Applied Biomedical Engineering",
    "Applied and Computational Mathematics",
    "Applied Physics",
    "Artificial Intelligence",
    "CS / Cybersecurity / ISE",
    "Chemical and Biomolecular Engineering",
    "Civil Engineering",
    "Climate, Energy, and Environmental Sustainability",
    "Computer Science",
    "Cybersecurity",
    "Data Analytics Engineering",
    "Data Science",
    "Electrical and Computer Engineering",
    "Energy and Power Systems Engineering",
    "Engineering Management",
    "Environmental Engineering",
    "Environmental Engineering and Science",
    "Environmental Planning and Management",
    "Financial Mathematics",
    "Healthcare Systems Engineering",
    "Industrial and Operations Engineering",
    "Information Systems Engineering",
    "Mechanical Engineering",
    "Materials Science and Engineering",
    "Robotics and Autonomous Systems",
    "Smart Manufacturing",
    "Space Engineering",
    "Systems Engineering",
    "Space Systems",
    "Architectural and Environmental Engineering",
    "Other",
}

_EXPECTED_HEADERS = [
    "code",
    "title",
    "program",
    "source_url",
    "verified_on",
    "next_offered",
]
_CODE_PATTERN = re.compile(r"^(?:EN\.)?([0-9]{3})[.\-]([0-9]{3})$")
_CATALOG_SOURCE_HOSTS = {"ep.jhu.edu", "e-catalogue.jhu.edu"}


def normalize_course_code(value: str) -> str:
    """Return a stable six-digit dotted course code."""
    match = _CODE_PATTERN.fullmatch(value.strip().upper())
    if match is None:
        raise CatalogError("course code must use 535.641, 535-641, or EN.535.641 format")
    return f"{match.group(1)}.{match.group(2)}"


def load_catalog(path: str | Path) -> dict[str, Course]:
    """Load the complete CSV atomically into a validated immutable mapping."""
    catalog_path = Path(path)
    try:
        with catalog_path.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != _EXPECTED_HEADERS:
                raise CatalogError(f"catalog headers must be {','.join(_EXPECTED_HEADERS)}")
            rows = list(reader)
    except FileNotFoundError as exc:
        raise CatalogError(f"catalog not found: {catalog_path}") from exc

    courses: dict[str, Course] = {}
    for row_number, row in enumerate(rows, start=2):
        if None in row:
            raise CatalogError(f"catalog row {row_number} has extra columns")
        code = normalize_course_code(row["code"])
        if code in courses:
            raise CatalogError(f"duplicate catalog course: {code}")
        title = row["title"].strip()
        program = row["program"].strip()
        if not title or len(title) > 200:
            raise CatalogError(f"catalog row {row_number} has an invalid title")
        if program not in PROGRAM_NAMES:
            raise CatalogError(f"catalog row {row_number} has an unknown program")
        source_url = row["source_url"].strip()
        parsed = urlparse(source_url)
        if (
            parsed.scheme != "https"
            or parsed.hostname not in _CATALOG_SOURCE_HOSTS
            or parsed.username
            or parsed.password
        ):
            raise CatalogError(f"catalog row {row_number} must use a public EP HTTPS source")
        try:
            verified_on = date.fromisoformat(row["verified_on"].strip())
        except ValueError as exc:
            raise CatalogError(f"catalog row {row_number} has an invalid verified_on date") from exc
        next_offered = row["next_offered"].strip()
        if next_offered != "TBD" and not re.fullmatch(
            r"(?:Spring|Summer|Fall|Intersession) \d{4}", next_offered
        ):
            raise CatalogError(f"catalog row {row_number} has an invalid next_offered value")
        courses[code] = Course(
            code=code,
            title=title,
            program=program,
            source_url=source_url,
            verified_on=verified_on,
            next_offered=next_offered,
        )
    if not courses:
        raise CatalogError("catalog must contain at least one course")
    return courses


def autocomplete(catalog: dict[str, Course], query: str) -> list[Course]:
    """Return at most 25 locally matched courses."""
    cleaned = query.strip().lower()
    matches = [
        course
        for course in catalog.values()
        if cleaned in course.code.lower()
        or cleaned in course.title.lower()
        or cleaned in course.program.lower()
    ]
    return sorted(matches, key=lambda course: course.code)[:25]


def course_channel_slug(course: Course) -> str:
    """Create a stable Discord channel slug without guessing a catalogue ID."""
    slug = re.sub(r"[^a-z0-9]+", "-", course.code.replace(".", "-").lower())
    title = re.sub(r"[^a-z0-9]+", "-", course.title.lower()).strip("-")
    combined = f"{slug}-{title}".strip("-")
    return combined[:40].rstrip("-")
