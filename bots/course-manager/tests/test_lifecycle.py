from __future__ import annotations

from course_manager.lifecycle import CourseSnapshot, preview_term_close


def test_close_preserves_course_needed_by_another_term() -> None:
    course = CourseSnapshot(
        code="535.641",
        status="active",
        terms=frozenset({"2027-spring", "2027-summer"}),
    )
    action = preview_term_close("2027-spring", [course])[0]
    assert action.action == "skip"
    assert action.reason == "course is used by another term"


def test_hold_repairs_block_and_kept_courses_skip() -> None:
    snapshots = [
        CourseSnapshot("100.001", "active", frozenset({"2027-spring"}), kept=True),
        CourseSnapshot("100.002", "active", frozenset({"2027-spring"}), held=True),
        CourseSnapshot(
            "100.003",
            "needs_repair",
            frozenset({"2027-spring"}),
            needs_repair=True,
        ),
    ]
    actions = preview_term_close("2027-spring", snapshots)
    assert [(action.code, action.action) for action in actions] == [
        ("100.001", "skip"),
        ("100.002", "block"),
        ("100.003", "block"),
    ]
