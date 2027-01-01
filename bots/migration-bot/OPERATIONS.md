# Migration Bot operations

## Pre-deploy

1. Use a separate Discord application and install it only in the replacement
   guild.
2. Keep Message Content, Members, and Presence privileged intents disabled.
3. Validate the manifest with `python -m migration validate`.
4. Put the approved manifest on the host at a read-only bind-mount path. Restart
   the service whenever that file changes because startup is atomic.
5. Fill exact `alias=snowflake` destination mappings. Aliases are 2-64
   lowercase letters, digits, or hyphens, so short names such as `ai` are
   valid.
6. Run sandbox preview, first publish, same-content retry, revised-content
   update, and `needs_repair` recovery drills.
7. Confirm a duplicate `/migration publish` updates nothing.
8. Keep `MIGRATION_BOT_MUTATIONS_ENABLED=false` until release review.
9. Rehearse changing one entry to `withdrawn` and `/migration withdraw` on the
   bot-owned message.
10. Run `jhu-ep-migration-bot --check-config` before every live connection.

## Publication

1. A Moderator opens the configured private `#bot-admin`.
2. Run `/migration preview <entry_id>`.
3. Verify the title, original summary, keywords, official sources, and legacy
   deep link.
4. Run `/migration publish <entry_id>`.
5. Use the returned Discord URL and operation ID for the publication record.

The bot claims publication state before sending. A successful retry is not
reposted; changed approved content updates the bot's own message. A changed
destination after publication requires manual reconciliation and is a visible
repair state.

## GHCR update

1. Review the workflow run and selected version/SHA tag.
2. Update `MIGRATION_BOT_IMAGE_TAG` deliberately.
3. Run `docker compose -f compose.ghcr.yaml pull`.
4. Validate configuration, then run the Compose `up -d` command.
5. Confirm the Gateway, configured guild, manifest load, and storage-open
   logs.
6. Keep the prior image tag available for rollback.

## Recovery

1. Pause the service.
2. Inspect `/migration status <entry_id>` and the bot logs.
3. Verify the destination message and configured channel.
4. Repair permissions, data, or Discord state.
5. Re-run `/migration publish` to retry only the unresolved operation.
6. Do not delete the SQLite row to work around a duplicate.

## Backup

Use an SQLite online backup and retain the reviewed manifest separately. The
database records message IDs and idempotent publication state; the manifest is
the public content source of truth. Keep encrypted backups and a second
operator.
