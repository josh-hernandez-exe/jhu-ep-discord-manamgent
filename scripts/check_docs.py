"""Check documentation coverage and relative Markdown links."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_PATHS = {
    "README.md",
    "branding/README.md",
    "creation/blueprint.md",
    "creation/course-request-guide.md",
    "creation/permissions.md",
    "creation/acceptance.md",
    "migration/README.md",
    "migration/schema.md",
    "bots/course-manager/README.md",
    "bots/course-manager/OPERATIONS.md",
    "bots/interaction-flows.md",
    "bots/migration-bot/README.md",
    "bots/migration-bot/OPERATIONS.md",
    "bots/migration-bot/privacy.md",
    "admin-maintenance/ownership.md",
    "admin-maintenance/privacy.md",
    "docs/execution-plan.md",
    "docs/systems/README.md",
    "docs/systems/server-creation.md",
    "docs/systems/migration-kit.md",
    "docs/systems/course-manager.md",
    "docs/systems/migration-bot.md",
    "docs/systems/branding.md",
    "docs/systems/operations.md",
}
LINK_PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def markdown_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.md")
        if "docs/initial-plan" not in path.as_posix()
        and ".venv" not in path.parts
        and ".git" not in path.parts
    )


def main() -> int:
    errors: list[str] = []
    for relative in sorted(REQUIRED_PATHS):
        if not (ROOT / relative).is_file():
            errors.append(f"missing required document: {relative}")

    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for ignored in ("docs/initial-plan/", ".local/"):
        if ignored not in gitignore:
            errors.append(f".gitignore missing {ignored}")

    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        for target in LINK_PATTERN.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path = target.split("#", maxsplit=1)[0]
            if not target_path:
                continue
            resolved = (path.parent / target_path).resolve()
            if not resolved.exists():
                errors.append(f"{path.relative_to(ROOT)} has broken link: {target}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"documentation check passed ({len(markdown_files())} Markdown files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
