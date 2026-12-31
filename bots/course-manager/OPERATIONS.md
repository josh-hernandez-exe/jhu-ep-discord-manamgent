# Course Manager operations

## Pre-deploy

1. Use a reviewed catalogue and valid `.env`.
2. Run unit tests, Ruff, mypy, and `docker compose config --quiet`.
3. Confirm the bot is installed in only the intended guild.
4. Confirm the configured role is below human/cosmetic roles and the Archive
   Access role is below it.
5. Rehearse authorization plus hidden create, sync, same-ID restore, term
   archive, and one Archive Access toggle in sandbox.
6. Prove the Active and Archive categories remain below 50 channels and the
   guild remains below the configured creation ceiling.
7. Back up the SQLite database with the SQLite online backup API.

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
5. Use `/ops status` with the repair UUID. A retry claims an unresolved create,
   restore, archive, or alert operation; a successful operation is not repeated.
6. Restore offline if required and reconcile observed Discord state.
7. Re-enable one narrow command set.

## Backup

Use an SQLite online backup, not a copy of the live WAL file. Keep encrypted
daily copies, separate keys, and a backup operator. Restore into an isolated
environment without live production identifiers before any production recovery.
The running process applies the documented metadata retention each day.

## Manual fallback

If the bot is down, members can record intent in `course-requests`, and
moderators use the scoped
[course operations](../../admin-maintenance/course-operations.md). Restore the
bot first where practical so the operation UUID and verified channel mapping
remain durable.
