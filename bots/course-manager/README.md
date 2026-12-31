# Course Manager

Course Manager is an optional, self-hosted Discord application. The launch
server does not depend on it. Its MVP is deliberately narrow:

- `/course info`
- `/course request`
- `/course adopt` (register an existing channel as `active` or `archived`)
- `/archive access`
- `/term set`
- `/ops status`

Requests use durable SQLite metadata, one serialized writer, and a
two-distinct-member review threshold. Idempotent notice operations expose a
repair UUID when a moderation notification fails, and a duplicate request can
retry an unresolved notice without reposting a successful one.

Adoption registers an exact manually created channel in an approved active or
archive category; it never guesses a channel by name and never moves or
recreates it. Adopting a course resolves pending requests for its current term.

Automatic channel creation, automatic archive/restore, and term close execution
are disabled by design. The pure planner has preview tests, but Discord mutation
requires a separate sandbox proof and release approval.

## Least-privilege installation

Create a separate sandbox application and a separate production application.
Use a Developer Team with 2FA and a backup maintainer.

Install only:

- scopes: `bot`, `applications.commands`
- Guilds intent
- no Members, Presences, or Message Content privileged intent
- no Administrator
- no Manage Server, Webhooks, Kick/Ban, or mass mentions

The targeted Archive Access command requires Manage Roles with the Archive
Access role below the bot role. If that residual privilege is not accepted,
disable the bot command and use native Onboarding/Channels & Roles.

## Local setup

Copy `.env.example` to `.env` and keep the bot token only in local/deployment
secrets. Replace every ID placeholder with the exact production or sandbox
value from the private live ledger.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
jhu-ep-course-manager --sync-commands
```

Command synchronization is explicit. Do not run it on every reconnect.

## Docker

```bash
docker compose config --quiet
docker compose up -d --build
```

The compose service exposes no port, runs as a non-root user, uses a durable
volume, and limits logs and memory. It assumes an existing reliable host. No
Vercel, Heroku, or public HTTP endpoint is required.

## Configuration

Every Discord ID and the guild ID are validated as decimal snowflakes. The
catalogue and category allowlists are validated before startup. A missing
category, role, or permission is a visible readiness error.

`COURSE_MANAGER_MUTATIONS_ENABLED` is retained as an explicit future gate and is
`false` in the example. The current release contains no channel-creation or
archive mutation command.

At startup and every 24 hours, the bot applies documented retention: resolved
requests age out after 90 days, resolved operations/audit after 180 days, and
old course-term actor IDs are removed. Unresolved repair operations remain.

## Data and privacy

Read [privacy.md](privacy.md) and the repository-wide
[privacy runbook](../../admin-maintenance/privacy.md). The bot stores request
metadata and operation IDs, not message content or a member profile.
