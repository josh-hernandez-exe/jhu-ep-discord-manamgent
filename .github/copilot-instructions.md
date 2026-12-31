# Copilot instructions

## Purpose

This repository supports the unofficial, student-and-alumni-run JHU EP
community Discord server. It contains reproducible server design, privacy-conscious migration
tooling, free/self-hosted bot code, and operator runbooks. It must not contain
private Discord conversations, member exports, invite links, bot tokens, or
environment-specific identifiers.

## Source-of-truth rules

- The public contract is documented under `creation/`, `migration/`,
  `bots/`, and `admin-maintenance/`.
- `docs/execution-plan.md` is the only release-status document. Keep it current
  when a capability moves from planned to implemented or from blocked to ready.
- A code or configuration change is not complete until its matching system
  document is updated in the same commit.
- Keep live guild, role, channel, and invite identifiers in `.local/`, which is
  gitignored.
- `docs/initial-plan/` is private working material and must never be committed.

## Safety and privacy boundaries

- Never add Discord tokens, personal user tokens, OAuth secrets, member lists,
  private messages, screenshots with member data, or copied conversation history.
- Never implement self-bot automation, scraping, webhook impersonation,
  automatic member transfer, mass direct messages, or transcript replay.
- Never send messages to the legacy Discord server; draft there only. Controlled
  messages in the replacement server remain allowed after the documented review.
- The Migration Bot is destination-only: never install it in the legacy server
  or give it source-guild/channel read access.
- Use Discord's native features first. Automation may assist moderation but must
  fail closed, use least privilege, and preserve a documented manual fallback.
- Do not publish an invite, send a public announcement, freeze the legacy
  server, or install a production bot without a human release review.
- Keep all examples synthetic. If a real identifier is needed at runtime, read
  it from validated local configuration or an environment variable.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `creation/` | Server blueprint, role model, permission boundaries, release checks |
| `migration/` | Credential-free manifest validation, deterministic rendering, diff |
| `bots/course-manager/` | Python Course Manager and self-hosting materials |
| `bots/migration-bot/` | Destination-only publisher for approved migration guides |
| `branding/` | Original, deterministic, non-official server mark |
| `admin-maintenance/` | Ownership, moderation, privacy, incidents, term operations |
| `docs/systems/` | Architecture and code-to-document change map |

## Python conventions

- Python 3.12+.
- Use the root `uv` workspace and single `uv.lock`; keep the shared environment
  at the ignored root `.venv` and do not create nested bot environments.
- Prefer small pure functions and typed, validated inputs.
- Use `ruff`, `pytest`, and `mypy`.
- Treat network and Discord calls as adapter boundaries; decision logic must be
  testable without Discord credentials.
- Use parameterized SQL, foreign keys, UTC timestamps, and explicit failures.
- A timeout or ambiguous Discord mutation is `needs_repair`, not success.

## Documentation stays in sync with code

Update these documents with behavior changes:

| Change area | Required documentation |
| --- | --- |
| `migration/**` | `migration/README.md`, `migration/schema.md`, `docs/systems/migration-kit.md` |
| `bots/course-manager/**` | `bots/course-manager/README.md`, `bots/course-manager/OPERATIONS.md`, `docs/systems/course-manager.md` |
| `bots/migration-bot/**` | `bots/migration-bot/README.md`, `bots/migration-bot/OPERATIONS.md`, `docs/systems/migration-bot.md` |
| Server roles/channels/permissions | `creation/blueprint.md`, `creation/permissions.md`, `creation/acceptance.md` |
| Moderation, incidents, privacy, retention | Matching page in `admin-maintenance/` |
| New subsystem | Add a row to `docs/systems/README.md` and a focused system page |

Run `uv run --frozen python scripts/check_docs.py` after documentation or layout
changes.

## Verification

Run the smallest relevant checks, then the full applicable suite:

```bash
uv sync --locked --all-packages
uv run --frozen python -m unittest discover -s migration/tests -v
uv run --frozen pytest -q
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen mypy
cd bots/course-manager
docker compose config --quiet
cd ../migration-bot
docker compose config --quiet
cd ../..
uv run --frozen python scripts/check_docs.py
```

Do not report a skipped or unavailable live Discord check as passed.

## Git and review

- Use Conventional Commits, for example `feat: add course request workflow`.
- Keep unrelated `.devcontainer/` changes out of project commits unless the
  requested change actually depends on them.
- Keep commits reviewable and focused. Tests and docs travel with behavior.
- Never amend or rewrite shared history unless explicitly requested.
