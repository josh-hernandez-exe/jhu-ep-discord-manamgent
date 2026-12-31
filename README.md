# JHU EP community Discord

Operational repository for the unofficial, student-run JHU Engineering for
Professionals Discord community.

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
| Operations and succession | [Admin and maintenance](admin-maintenance/README.md) |
| Original server icon and generator | [Branding](branding/README.md) |
| Architecture and code change map | [System docs](docs/systems/README.md) |

## Current delivery model

1. Build and validate the replacement server privately.
2. Enable Community, Rules Screening, Onboarding, AutoMod, and a clear server
   guide using Discord-native features.
3. Invite moderators and faculty reviewers before any public cutover.
4. Keep legacy links and original conversations in the legacy server; publish
   newly written searchable summaries rather than replaying message history.
5. Use the Course Manager for routine request, restore, and term-archive
   automation. Moderators retain the documented narrow manual fallback for an
   outage or an operation marked `needs_repair`.

## Safety status

No bot token, Discord invite, member list, or historical message content belongs
in this repository. Live identifiers are kept only in the gitignored `.local/`
directory. Public commits must use the sanitized configuration examples.

## Development

The offline migration toolkit uses only the Python standard library:

```bash
python -m unittest discover -s migration/tests -v
```

The optional bot has its own isolated environment and dependency set:

```bash
cd bots/course-manager
python -m pytest -q
python -m ruff check .
python -m mypy .
```

Run documentation checks from the repository root:

```bash
python scripts/check_docs.py
```

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and
[.github/copilot-instructions.md](.github/copilot-instructions.md) before
changing the repository.
