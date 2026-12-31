from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from scripts.build_ep_catalog import CatalogBuildError, build_rows

from course_manager.catalog import (
    CatalogError,
    Course,
    course_channel_slug,
    load_catalog,
    normalize_course_code,
)


@pytest.mark.parametrize("value", ["535.641", "535-641", "EN.535.641", " en.535.641 "])
def test_course_codes_normalize(value: str) -> None:
    assert normalize_course_code(value) == "535.641"


@pytest.mark.parametrize(
    "value",
    ["535641", "EN535.641", "535..641", "\uff15\uff13\uff15.\uff16\uff14\uff11", "<@123>"],
)
def test_invalid_course_codes_are_rejected(value: str) -> None:
    with pytest.raises(CatalogError):
        normalize_course_code(value)


def test_channel_slug_is_bounded_and_derived_from_catalogue() -> None:
    course = Course(
        code="535.641",
        title="Mathematical Methods for Engineers",
        program="Applied and Computational Mathematics",
        source_url="https://example.edu/course",
        verified_on=date(2026, 12, 31),
    )
    slug = course_channel_slug(course)
    assert slug == "535-641-mathematical-methods-for-enginee"
    assert len(slug) <= 40


def test_checked_in_catalog_has_complete_official_coverage() -> None:
    catalog = load_catalog(Path(__file__).parents[1] / "catalog.csv")

    assert len(catalog) == 325
    assert catalog["525.631"].next_offered == "Spring 2027"
    assert catalog["525.631"].source_url.startswith("https://ep.jhu.edu/courses/")


def test_public_browser_export_is_normalized_without_network_access(
    tmp_path: Path,
) -> None:
    source = tmp_path / "export.json"
    source.write_text(
        """
        [{
          "code": "999.999",
          "title": "New Course",
          "program": "TBD",
          "source_url": "https://ep.jhu.edu/courses/999999-new-course/",
          "next_offered": "Spring 2027 Open",
          "description": "Public course description."
        }]
        """,
        encoding="utf-8",
    )

    rows = build_rows(source, date(2026, 12, 31))

    assert rows == [
        {
            "code": "999.999",
            "title": "New Course",
            "program": "Other",
            "source_url": "https://ep.jhu.edu/courses/999999-new-course/",
            "verified_on": "2026-12-31",
            "next_offered": "Spring 2027",
        }
    ]


def test_public_browser_export_rejects_non_ep_source(tmp_path: Path) -> None:
    source = tmp_path / "export.json"
    source.write_text(
        """
        [{
          "code": "999.999",
          "title": "New Course",
          "program": "Other",
          "source_url": "https://example.com/course",
          "next_offered": "TBD",
          "description": ""
        }]
        """,
        encoding="utf-8",
    )

    with pytest.raises(CatalogBuildError):
        build_rows(source, date(2026, 12, 31))
