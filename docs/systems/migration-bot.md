# Migration Bot system

```mermaid
flowchart LR
    Curator[Human curator] --> Manifest[Approved JSON manifest]
    Manifest --> Validate[Offline validator]
    Validate --> Preview[Private bot-admin preview]
    Preview --> Publish[Destination-only publisher]
    Publish --> Channel[Mapped replacement channel]
    Manifest --> Site[Static public summary site]
    Site --> Google[Search engines]
```

## Release boundary

The separately created **JHU EP Migration Bot** installs only in the
replacement guild. It is not installed in the legacy server and never reads
Discord Message Content. It does not know a source-guild ID, source-channel
mapping, user token, or message-history permission.

Human curators continue to do the judgment that automation cannot safely
perform:

1. Open an approved public legacy conversation manually.
2. Link the first relevant message.
3. Write an original summary and search keywords.
4. Obtain second-review approval and record a destination alias.

Destination aliases are stable 2-64-character lowercase slugs containing
letters, digits, or hyphens. This permits short program aliases such as `ai`
without relaxing the exact channel-ID mapping requirement.

The bot validates the committed/mounted manifest and publishes only entries
whose state is `approved`. Its commands run only for Admin/Moderator roles in
the configured `#bot-admin`. A retry is idempotent; changed approved content
updates the bot's own prior message. A destination change is `needs_repair`
until the old message is reconciled. An entry marked `withdrawn` can use
`/migration withdraw` to replace the bot-authored message with a neutral notice.

## Web search and Discord Web Presence

The static site is the deterministic Google-indexable surface. It has one HTML
page per approved summary, an index, a sitemap, `robots.txt`, no JavaScript, and
no reviewer or member identity. A manual GitHub Pages workflow reads the
approved public manifest from the protected
`MIGRATION_PUBLIC_MANIFEST_JSON` environment secret so real legacy link IDs are
not tracked in Git. Actual deployment waits for a reviewed manifest, public
base URL, and the repository's public release.

Discord now exposes
[Discoverable Server Web Presence](https://support.discord.com/hc/en-us/articles/44049845164823-Discoverable-Server-Web-Presence),
but only the owner or a member with Administrator can change it, and bots
cannot. Public channels are included by default when the server becomes
Discoverable. Its Channel Messages mode can expose member-authored messages,
and [content controls](https://support.discord.com/hc/en-us/articles/44302319454359-Discoverable-Content-on-the-Web)
warn that search-engine caches may outlive later removal.

Current policy is therefore:

- keep Discord Web Presence off while the replacement remains private;
- do not enable Channel Messages on general member discussion;
- if an authorized Admin later enables Discoverability, first deselect every
  channel, then opt in only the approved guide destination(s) after a privacy
  review;
- prefer Channel Summaries or the deterministic static site over raw member
  messages for migrated legacy knowledge.

## Permissions and persistence

The bot needs View Channels, Read Message History, and Send Messages in
allowlisted destination channels. It needs no privileged intents, Embed Links,
Manage Channels, Manage Messages, Kick/Ban, Webhooks, or Administrator.

SQLite stores publication IDs, content hashes, mapped channel IDs, bot-owned
message IDs, state, and operator IDs. Operator IDs age out after 180 days.
Unresolved repair state remains durable. The manifest is the public content
source of truth; the database is only delivery state.

## Change obligations

Update `bots/migration-bot/README.md`, `OPERATIONS.md`, `privacy.md`, the
migration toolkit pages, privacy runbooks, tests, and `docs/execution-plan.md`
when publication, retention, destination mapping, or web-indexing behavior
changes.
