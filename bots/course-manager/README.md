# Course Manager

Course Manager is the self-hosted implementation of the bot-owned course
lifecycle. The server can be built without it, but routine course creation,
restoration, and term archival should not be operated as a volunteer queue once
the bot is deployed. Its MVP is deliberately narrow:

- `/course info`
- `/course request`
- `/course approve` (Moderator-only, in `#bot-admin`, for an unlisted course)
- `/course reject` (Moderator-only, in `#bot-admin`, for the current term)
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
evaluates all active managed course channels near the configured term close.
If the process starts before OAuth installation completes, the worker keeps
retrying and waits for the configured guild instead of terminating.
The default archive target is May 31 for spring, August 31 for summer, and
December 31 for fall; an operator can override a term's exact date. These are
maintenance targets rather than public response guarantees.
Human moderator action is limited to policy holds, permissions repair, and the
exceptional catalogue case where a genuinely new course is absent from the
reviewed EP snapshot.

The checked-in catalogue covers 325 public EP course pages and includes title,
program, direct source URL, next-offered term, and verification date. Full
descriptions remain on the linked official pages rather than being copied into
this public repository. Refresh it through the public browser, save the review
export outside the repository's public content, and build atomically:

```bash
uv run --frozen python scripts/build_ep_catalog.py /path/to/public-export.json \
  --verified-on YYYY-MM-DD \
  --out bots/course-manager/catalog.csv
uv run --frozen pytest -q
```

The build script does not log in, fetch a URL, or bypass Cloudflare. SIS is a
human verification aid for term-by-term sections; its authenticated pages,
student context, and section data are never scraped into the repository or
queried by the bot. The operator export is a JSON array containing only code,
title, program, source URL, and next-offered text; any page body text is
discarded by the builder.

Catalogued requests are automatic. A code absent from the public catalogue can
include its official title in `/course request`. Two distinct eligible requests
produce one idempotent `#bot-admin` alert. Only a Moderator or Admin in that
private channel may approve or reject it. Approval records the verified title,
program, public JHU source, reviewer, and reason; if threshold demand is already
present, the bot then creates the same persistent channel automatically.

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

Moderator commands that can change bot-owned course metadata are restricted to
the configured `#bot-admin` channel as well as by role. The Archive Access role
must be below the bot role. If that residual Manage
Roles privilege is not accepted, disable the bot command and use native
Onboarding/Channels & Roles.

## Local setup

Copy `.env.example` to `.env` in this directory and keep the bot token only in
local/deployment secrets. Replace every ID placeholder with the exact
production or sandbox value from the private live ledger. The bot reads `.env`
from its current working directory, so run the commands below from
`bots/course-manager`.

```bash
# Run from the repository root.
uv sync --locked --all-packages
uv run --frozen pytest -q
cd bots/course-manager
cp .env.example .env
# Fill the values in .env.
uv run --frozen jhu-ep-course-manager --check-config
uv run --frozen jhu-ep-course-manager --sync-commands
```

The repository has one root `.venv`; this bot is an editable workspace member,
not a separately managed Python environment. Its `pyproject.toml` declares only
the production package and runtime dependencies. Shared test/lint/type-check
tools belong to the root development dependency group.

Command synchronization is explicit. Do not run it on every reconnect.

## Docker

### Local development build

```bash
docker compose config --quiet
docker compose up -d --build
```

The development compose file builds the image from the current checkout. The
service exposes no port, runs as a non-root user, uses a durable volume, and
limits logs and memory. It assumes an existing reliable host. No Vercel,
Heroku, or public HTTP endpoint is required.

The build context is the repository root so the image can consume the same
locked workspace. It installs only the `jhu-ep-course-manager` package with
`uv sync --package`; development tools from the root dependency group are not
copied into the production environment.

### GHCR homelab deployment

[compose.ghcr.yaml](compose.ghcr.yaml) is the copy-paste example for a homelab
or other self-hosted Docker host. It uses the image published by
`.github/workflows/publish-course-manager.yml`:

```bash
cp .env.example .env
# Fill in .env and replace IDs with the private live values.
docker compose -f compose.ghcr.yaml pull
docker compose -f compose.ghcr.yaml up -d
docker compose -f compose.ghcr.yaml logs --tail=100 course-manager
```

The default image tag is `latest`. For production, pin an immutable release in
the host's Compose `.env` file:

```dotenv
COURSE_MANAGER_IMAGE_TAG=0.1.0
```

Release tags use the version without the leading `v`; a Git tag `v0.1.0`
publishes image tag `0.1.0`. Each build also receives an immutable short-SHA
tag. Avoid automatically updating a production bot to `latest`; pull a chosen
version and record it in the host's deployment inventory.

On the first setup, merge the publishing workflow and run **Publish Course
Manager image** manually from the repository's Actions tab, or push a change
under `bots/course-manager/`. No registry username, password, or PAT is needed
in GitHub Actions; the workflow uses its short-lived repository
`GITHUB_TOKEN`.

GHCR packages are private by default. During the private-repository phase,
keep the `jhu-ep-course-manager` package private and authenticate the Docker
host before pulling:

1. Create a GitHub classic personal access token with only `read:packages`.
2. Confirm the token owner can read this repository and authorize the token
   for organization SSO if required.
3. Run `docker login ghcr.io -u YOUR_GITHUB_USERNAME` on the homelab and enter
   the token at the password prompt.
4. Use a Docker credential helper where available and protect
   `~/.docker/config.json`; never commit the token or put it in Compose.

The homelab only needs `read:packages`; publishing uses the repository's
short-lived `GITHUB_TOKEN` in GitHub Actions. Package visibility is separate
from repository visibility. After the repository becomes public, make the
`jhu-ep-course-manager` package public as well. Once the package is public,
anonymous pulls work and the `docker login` step is unnecessary. If the
repository is public but the package remains private, Docker authentication is
still required. If the repository remains private, do not expose the image
package unless that disclosure has been explicitly reviewed.

GitHub currently bills GHCR storage and data transfer at no cost. GitHub
Actions build minutes for a private repository still follow the account plan,
so a private project should monitor Actions usage rather than package storage.
Public repository/package usage is the no-cost path for long-term
distribution; review [GitHub Packages billing](https://docs.github.com/en/billing/concepts/product-billing/github-packages)
and the [Container Registry
guide](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
before release.

The publishing workflow produces a multi-architecture image (`linux/amd64`
and `linux/arm64`). It contains application code and the public catalogue
only. Discord tokens, `.env`, local identifiers, and the SQLite database stay
outside the image.

To keep one homelab-wide `compose.yaml`, copy the `course-manager` service and
the `course-manager-data` volume from the example into that file, and keep its
`.env` values in the deployment host's private secret/configuration area.

## Configuration

Every Discord ID and the guild ID are validated as decimal snowflakes. The
catalogue and category allowlists are validated before startup. A missing
category, role, or permission is a visible readiness error.

`COURSE_MANAGER_MUTATIONS_ENABLED` is an explicit emergency gate. The example
sets it to `true` because course lifecycle is the bot's primary job. If a
sandbox permission or capacity proof has not passed, set it to `false` before
deployment; the bot will report repair rather than silently fall back to
volunteer approvals.

Set `COURSE_MANAGER_CURRENT_TERM` to bootstrap an uninitialized database.
`COURSE_MANAGER_TERM_END_DATE` is optional: leaving it blank uses the May 31,
August 31, or December 31 seasonal target. An explicit configured date updates
only that same persisted term. A later `/term set` remains authoritative after
restart.

Before a Discord connection, validate the local environment without exposing
the token:

```bash
uv run --frozen jhu-ep-course-manager --check-config
```

At startup and every 24 hours, the bot applies documented retention: resolved
requests age out after 90 days, resolved operations/audit after 180 days, and
old course-term actor IDs are removed. Unresolved repair operations remain.

## Data and privacy

Read [privacy.md](privacy.md) and the repository-wide
[privacy runbook](../../admin-maintenance/privacy.md). The bot stores request
metadata and operation IDs, not message content or a member profile.
