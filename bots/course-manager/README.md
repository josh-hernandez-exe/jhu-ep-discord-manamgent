# Course Manager

Course Manager is an optional, self-hosted Discord application. The launch
server does not depend on it. Its MVP is deliberately narrow:

- `/course info`
- `/course request`
- `/course adopt` (register an existing channel as `active` or `archived`)
- `/course policy` (set `keep-active`, `hold`, or `clear` as an operator)
- `/archive access`
- `/term set`
- `/ops status`

Requests use durable SQLite metadata, one serialized writer, and a
two-distinct-member action threshold. Idempotent operations expose a repair
UUID when Discord state cannot be confirmed. Routine course creation and
restoration do not wait for volunteer review.

Adoption is an exceptional recovery command. It registers an exact manually
created channel in an approved active or archive category; it never guesses a
channel by name and never moves or recreates it. Adopting a course resolves
pending requests for its current term.

The bot owns routine lifecycle operations when deployed with
`COURSE_MANAGER_MUTATIONS_ENABLED=true`. Two distinct eligible requests
automatically create or restore a course channel. A scheduled 15-minute worker
automatically archives eligible channels at each configured official term end.
Volunteers are required only for policy holds, permissions repair, and unusual
catalogue corrections.

## Least-privilege installation

Create a separate sandbox application and a separate production application.
Use a Developer Team with 2FA and a backup maintainer.

Install only:

- scopes: `bot`, `applications.commands`
- Guilds intent
- no Members, Presences, or Message Content privileged intent
- View Channels, Read Message History, and Send Messages
- Manage Channels; adapter mutations are restricted to configured category IDs
- Manage Roles; the adapter only toggles the configured Archive Access role
- no Administrator
- no Manage Server, Webhooks, Kick/Ban, or mass mentions

The Archive Access role must be below the bot role. If that residual Manage
Roles privilege is not accepted, disable the bot command and use native
Onboarding/Channels & Roles.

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

`COURSE_MANAGER_MUTATIONS_ENABLED` is an explicit emergency gate. The example
sets it to `true` because course lifecycle is the bot's primary job. If a
sandbox permission or capacity proof has not passed, set it to `false` before
deployment; the bot will report repair rather than silently fall back to
volunteer approvals.

Set `COURSE_MANAGER_CURRENT_TERM` and `COURSE_MANAGER_TERM_END_DATE` together.
The explicit end date is loaded only as a bootstrap for an uninitialized
database or to update that same persisted term. A later `/term set` remains
authoritative after restart.

At startup and every 24 hours, the bot applies documented retention: resolved
requests age out after 90 days, resolved operations/audit after 180 days, and
old course-term actor IDs are removed. Unresolved repair operations remain.

## Data and privacy

Read [privacy.md](privacy.md) and the repository-wide
[privacy runbook](../../admin-maintenance/privacy.md). The bot stores request
metadata and operation IDs, not message content or a member profile.
