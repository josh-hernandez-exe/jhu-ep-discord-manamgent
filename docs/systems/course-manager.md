# Course Manager system

```mermaid
flowchart LR
    Commands[Guild slash commands] --> Auth[Guild and actor checks]
    Auth --> Planner[Pure validation and lifecycle logic]
    Planner --> Store[(SQLite metadata)]
    Store --> Adapter[Narrow Discord adapter]
    Adapter --> Discord[Allowlisted Discord actions]
    Adapter --> Verify[Observed-state check]
    Verify --> Store
```

## Current release boundary

The implemented bot can:

- return public course and channel information
- record distinct, quota-limited course requests
- use a 325-course, reviewed public EP catalogue with official source links,
  program, and next-offered term
- create or restore a course after the configured distinct-request threshold
- queue an unlisted course for one moderator-only `#bot-admin` review after the
  same threshold, without reading channel message history
- let a Moderator approve or reject the exception only in `#bot-admin`, and
  immediately create the approved channel when demand is already sufficient
- adopt an exact existing active or archived course channel in an approved
  category and resolve pending requests for that term
- set or clear an exceptional keep/hold policy for a registered course
- toggle only the configured Archive Access role
- set an open term
- return a durable operation status
- create a course automatically after two eligible requests
- restore an archived course automatically after two eligible requests
- evaluate every active managed course near the configured term close and
  archive eligible courses without a volunteer approval queue

It cannot:

- delete Discord channels or message history
- read Message Content
- enumerate the whole member list
- replay or export history
- operate in an unconfigured guild

The lifecycle planner provides deterministic close previews for overlap, keep,
hold, archived, and repair decisions. The adapter then executes only
allowlisted category moves or creates and verifies the observed category.
Default planning targets are May 31, August 31, and December 31; `/term set`
can override the next target. Before guild installation, an authenticated
process keeps its lifecycle scheduler alive and retries when the configured
guild becomes visible; this wait state does not count as command readiness.

## Deployment and persistence

The container is a long-lived Discord Gateway worker, not a web service. It
requires no public port. Production images are published from
`.github/workflows/publish-course-manager.yml` to GitHub Container Registry for
both AMD64 and ARM64. The homelab can therefore run a version-pinned
`ghcr.io` image without cloning this repository or maintaining a build host.

Course Manager remains an independent Python package with its own
`bots/course-manager/pyproject.toml`. It is a member of the repository-level uv
workspace, which supplies one root `uv.lock`, one ignored root `.venv`, Python
3.12, and shared test/lint/type-check tools. The container build uses the
repository root as its context and asks uv for this package only, so production
does not receive the development dependency group.

SQLite is the bot's embedded durable metadata store, not an external database
service. It records course-to-channel mappings, request uniqueness and quotas,
term associations, policy holds, approved/rejected catalogue exceptions, and
idempotency/repair state. Discord remains
the observed source of truth for channel existence, category, and permissions.
The named `/data` volume is the persistence boundary and requires encrypted
online SQLite backups.

GHCR package visibility is independent of repository visibility. Private
packages require a read-only package credential on the deployment host;
anonymous pulls work only after the package itself is public. Tokens are
operator-owned deployment credentials and are never baked into the image or
Compose file.

The public EP catalogue is a reviewed snapshot. A standard-library build
script converts a manually produced public browser export into `catalog.csv`
with exact code/source validation. The bot and CI never scrape EP, SIS, or
authenticated student pages. SIS is reserved for a human moderator's
exceptional verification of a course absent from the public directory.

## Change obligations

Update this page, `bots/course-manager/README.md`, `OPERATIONS.md`, privacy
documentation, tests, and the execution plan whenever a command or mutation
boundary changes.
