# Course Manager operations

## Pre-deploy

1. Use a reviewed catalogue and valid `.env`.
2. Run `uv sync --locked --all-packages`, the repository test/lint/type checks,
   `jhu-ep-course-manager --check-config`, and both Compose validation commands.
3. Confirm the bot is installed in only the intended guild.
4. Confirm the configured role is below human/cosmetic roles and the Archive
   Access role is below it.
5. Rehearse authorization plus hidden create, sync, same-ID restore, term
   archive, and one Archive Access toggle in sandbox.
6. Prove the Active and Archive categories remain below 50 channels and the
   guild remains below the configured creation ceiling.
7. Rehearse one unknown course: two distinct requests, one `#bot-admin` alert,
   one moderator-only approval, and creation through the same durable
   operation path. Repeat with rejection and verify pending requests close.
8. Back up the SQLite database with the SQLite online backup API.

## Startup

The bot refuses invalid settings and catalogues. Readiness includes:

- Gateway connection
- one configured guild
- valid category/role/channel IDs
- compatible schema
- successful storage open

An authenticated process may wait safely before the first guild installation:
it logs a missing configured guild and retries on the 15-minute lifecycle tick.
Do not treat that pre-install Gateway connection as readiness for slash commands.

Dependency state comes from the root `uv.lock`. A deployment image installs
only the `jhu-ep-course-manager` workspace package, while the repository's root
`.venv` contains the development dependency group. Never run `pip` or create a
second environment under this directory.

## GHCR deployment

The supported self-hosted deployment uses
[compose.ghcr.yaml](compose.ghcr.yaml) with a version-pinned image. Pin
`COURSE_MANAGER_IMAGE_TAG` in the deployment host's Compose `.env`; `latest` is
for initial evaluation only.

Publishing uses the repository's `GITHUB_TOKEN`; no long-lived registry secret
belongs in repository or Actions secrets. The first package is private by
default. Confirm the package's connection to this repository, access policy,
and visibility in GitHub before treating the image as deployable.

While the GHCR package is private, the host needs one classic GitHub token with
`read:packages`, owned by an account that can read this repository:

```bash
docker login ghcr.io -u YOUR_GITHUB_USERNAME
docker compose -f compose.ghcr.yaml pull
docker compose -f compose.ghcr.yaml config --quiet
docker compose -f compose.ghcr.yaml up -d
```

Enter the token at Docker's password prompt. Do not pass it on the command
line, store it in Compose, or commit it. On a host where the package is public,
authentication is not required. A public repository does not automatically
make an already-private package public; visibility must be checked separately.
After making the package public, remove or rotate the homelab PAT if it is no
longer needed and run a logged-out pull test to prove anonymous access.

For an image update:

1. Review the workflow run and the exact version/SHA tag it published.
2. Update `COURSE_MANAGER_IMAGE_TAG` intentionally.
3. Run the pull, config, and up commands.
4. Confirm the Gateway, configured guild, and storage-open logs.
5. Keep the prior tag available for rollback.

Images do not contain live identifiers, secrets, or database files. Keep the
SQLite volume attached across updates. GitHub Actions publishes with
`GITHUB_TOKEN`; that publishing credential is not valid for or stored on the
homelab.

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

The named `course-manager-data` volume contains the live database. Verify that
the backup includes a valid SQLite online backup before replacing the volume
or changing image tags.

## Manual fallback

If the bot is down, members can record intent in `course-requests`, and
moderators use the scoped
[course operations](../../admin-maintenance/course-operations.md). Restore the
bot first where practical so the operation UUID and verified channel mapping
remain durable.
