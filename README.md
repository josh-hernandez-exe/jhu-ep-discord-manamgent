# JHU EP community Discord

Operational repository for the unofficial, student-and-alumni-run JHU
Engineering for Professionals Discord community.

The replacement server uses native Discord features first, keeps the legacy
server separate as a reference, and adds only free or self-hosted tools where a
measured gap remains. The server never claims to be an official Johns Hopkins
University service.

## Repository map

| Area | Start here |
| --- | --- |
| Current execution and remaining blockers | [Execution plan](docs/execution-plan.md) |
| Reproducible server design | [Server blueprint](creation/blueprint.md) |
| Role and channel permission boundaries | [Permissions](creation/permissions.md) |
| Offline migration manifest toolkit | [Migration toolkit](migration/README.md) |
| Self-hosted course bot | [Course Manager](bots/course-manager/README.md) |
| Destination-only migration publisher | [Migration Bot](bots/migration-bot/README.md) |
| Operations and succession | [Admin and maintenance](admin-maintenance/README.md) |
| Official shield icon assets and generator | [Branding](branding/README.md) |
| Architecture and code change map | [System docs](docs/systems/README.md) |

## Current delivery model

1. Build and validate the replacement server privately.
2. Enable Community, Rules Screening, Onboarding, AutoMod, and a clear server
   guide using Discord-native features.
3. Staff the server with current-student/alumni moderators. Invite willing
   faculty reviewers as an optional enhancement, not a launch dependency.
4. Keep legacy links and original conversations in the legacy server; publish
   newly written searchable summaries rather than replaying message history.
5. Use the Course Manager for routine request, restore, and term-archive
   automation. Moderators retain the documented narrow manual fallback for an
   outage or an operation marked `needs_repair`.
6. Use the separate Migration Bot only to publish those already-reviewed
   summaries in mapped replacement-server channels; it never crawls legacy
   Discord history.
7. Publish the same approved summaries to a public static site for Google
   indexing. Native Discord Web Presence remains off until a human release
   review of discoverability and member privacy.

## Safety status

No bot token, Discord invite, member list, or historical message content belongs
in this repository. Live identifiers are kept only in the gitignored `.local/`
directory. Public commits must use the sanitized configuration examples.

## Development

This is a Python monorepo managed as one [uv](https://docs.astral.sh/uv/)
workspace:

- the root `pyproject.toml` owns shared development tools and the repository's
  single `uv.lock`
- each independently deployable bot under `bots/` owns its own
  `pyproject.toml`, runtime dependencies, CLI, and container
- `migration/` is a shared standard-library workspace package consumed by the
  Migration Bot; `scripts/` remain direct standard-library utilities
- one root `.venv` is intentional and is the workspace interpreter target; do
  not create nested bot environments

From the repository root, bootstrap the complete workspace:

```bash
uv sync --locked --all-packages
```

Run the repository checks with the locked environment:

```bash
uv run --frozen python -m unittest discover -s migration/tests -v
uv run --frozen pytest -q
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen mypy
uv run --frozen python scripts/check_docs.py
```

Add a future bot by creating `bots/<name>/pyproject.toml`, adding that path to
`members` in the root workspace, and regenerating `uv.lock` with `uv lock`.
Production images use `uv sync --package <bot-project-name>` so they install
only that bot's runtime dependencies, not the repository's test tools.

The `.venv` directory stays ignored and disposable. The committed
`pyproject.toml`, `uv.lock`, and `.python-version` are the reproducible inputs.
The development container uses Python 3.12, installs the pinned uv version,
creates the same root `.venv`, and syncs all locked workspace packages.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and
[.github/copilot-instructions.md](.github/copilot-instructions.md) before
changing the repository.
