from __future__ import annotations

import pytest

from course_manager.catalog import CatalogError, normalize_course_code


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
