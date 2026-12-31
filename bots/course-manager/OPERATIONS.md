# Course Manager operations

## Pre-deploy

1. Use a reviewed catalogue and valid `.env`.
2. Run unit tests, Ruff, mypy, and `docker compose config --quiet`.
3. Confirm the bot is installed in only the intended guild.
4. Confirm the configured role is below human/cosmetic roles and the Archive
   Access role is below it.
5. Rehearse command authorization and one Archive Access toggle in sandbox.
6. Back up the SQLite database with the SQLite online backup API.

## Startup

The bot refuses invalid settings and catalogues. Readiness includes:

- Gateway connection
- one configured guild
- valid category/role/channel IDs
- compatible schema
- successful storage open

## Incident

1. Pause the service.
2. Record operation UUIDs from `#bot-admin`.
3. Use the manual course workflow.
4. Repair token, permission, or data state.
5. Use `/ops status` with the repair UUID. A duplicate request retries only an
   unresolved moderation notice; a successful notice is not reposted.
6. Restore offline if required and reconcile observed Discord state.
7. Re-enable one narrow command set.

## Backup

Use an SQLite online backup, not a copy of the live WAL file. Keep encrypted
daily copies, separate keys, and a backup operator. Restore into an isolated
environment without live production identifiers before any production recovery.
The running process applies the documented metadata retention each day.

## Manual fallback

If the bot is down, members still use `course-requests`, and moderators follow
[course operations](../../admin-maintenance/course-operations.md). No outage
requires channel creation by a broad-privilege bot.
