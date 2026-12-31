"""Pure term-close preview logic."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CourseSnapshot:
    code: str
    status: str
    terms: frozenset[str]
    kept: bool = False
    held: bool = False
    needs_repair: bool = False


@dataclass(frozen=True, slots=True)
class CloseAction:
    code: str
    action: str
    reason: str


def preview_term_close(target_term: str, snapshots: list[CourseSnapshot]) -> list[CloseAction]:
    """Plan a term close without network or database writes."""
    actions: list[CloseAction] = []
    for course in sorted(snapshots, key=lambda item: item.code):
        if target_term not in course.terms:
            continue
        if course.needs_repair:
            actions.append(CloseAction(course.code, "block", "course needs repair"))
        elif course.held:
            actions.append(CloseAction(course.code, "block", "course is on moderation hold"))
        elif course.kept:
            actions.append(CloseAction(course.code, "skip", "course is kept active"))
        elif any(term != target_term for term in course.terms):
            actions.append(CloseAction(course.code, "skip", "course is used by another term"))
        elif course.status == "archived":
            actions.append(CloseAction(course.code, "skip", "course is already archived"))
        elif course.status == "active":
            actions.append(CloseAction(course.code, "archive", "eligible for automatic archive"))
        else:
            actions.append(CloseAction(course.code, "block", "course is not active"))
    return actions
