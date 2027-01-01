# Migration Bot

Migration Bot is a separate Discord application for the replacement server. It
publishes only guides that already exist in a validated, approved manifest.
Despite its name, it is not a scraper and is not installed in the legacy
server.

## Why destination-only

The bot never reads Discord message history, never subscribes to Message
Content, and never connects to or posts in the legacy server. A moderator
manually selects a public legacy message link, writes an original summary and
keywords, and gets a second reviewer to approve the manifest entry. The bot
then previews and publishes that reviewed text in the configured replacement
destination channel.

This is the narrowest safe division of work:

1. Human curation identifies a high-value public conversation.
2. The offline manifest validator rejects unsafe drafts and missing links.
3. The bot publishes or updates only approved text.
4. SQLite stores one durable publication record per entry so retries do not
   duplicate a guide.
5. The bot never guesses a source channel mapping or channel name.

## Commands

- `/migration preview <entry_id>`
- `/migration publish <entry_id>`
- `/migration withdraw <entry_id>`
- `/migration status <entry_id>`

All commands are restricted to Admin/Moderator roles and the configured
`#bot-admin` channel. Preview is ephemeral and does not mutate Discord.
Publishing creates a message or updates the bot's own prior message if the
approved manifest content changed.
Withdrawal edits the same bot-owned message to a neutral notice after the
manifest state changes to `withdrawn`.

## Least privilege

Install only:

- scopes: `bot`, `applications.commands`
- Guilds intent
- no Members, Presence, or Message Content privileged intent
- View Channels, Read Message History, and Send Messages
- no Administrator, Manage Channels, Manage Messages, Kick/Ban, or Webhooks

Install the bot only in the replacement guild. It must not be added to the
legacy server.

## Workspace and local setup

This bot is a second independent package in the repository's uv workspace:

```bash
uv sync --locked --all-packages
uv run --frozen pytest -q
uv run --frozen jhu-ep-migration-bot --check-config
uv run --frozen jhu-ep-migration-bot --sync-commands
```

Copy `.env.example` to `.env` in this directory. Put the reviewed manifest at
the configured read-only mount and map every destination alias to an exact
replacement-server channel snowflake:

```dotenv
MIGRATION_BOT_DESTINATION_CHANNELS=systems-engineering=123456789012345678,computer-science=123456789012345679
```

Aliases contain 2-64 lowercase letters, digits, or hyphens. Short program
aliases such as `ai` are valid.

`MIGRATION_BOT_MUTATIONS_ENABLED` defaults to `false`. Enable it only after a
sandbox publish/update drill and a human application release review.

## Docker

```bash
cp .env.example .env
cp /path/to/reviewed-approved-manifest.json approved-manifest.json
docker compose config --quiet
docker compose up -d --build
```

The image contains application code and the migration toolkit, not a live
manifest or secrets. The read-only manifest is mounted from the deployment
host; SQLite lives in the named `/data` volume. Compose exposes no public port.
Replace or update the manifest only through the reviewed release process, then
restart the bot so it loads the new approved content.

The repository also publishes the multi-architecture
`ghcr.io/josh-hernandez-exe/jhu-ep-migration-bot` image:

```bash
docker compose -f compose.ghcr.yaml pull
docker compose -f compose.ghcr.yaml up -d
```

Pin `MIGRATION_BOT_IMAGE_TAG` to a reviewed version in production. Package
visibility is separate from repository visibility; private GHCR packages need
the host's read-only package credential, while a reviewed public package can
be pulled anonymously.

See [OPERATIONS.md](OPERATIONS.md) for publication recovery and backup steps.
