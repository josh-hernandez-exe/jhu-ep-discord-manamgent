# System map

```mermaid
flowchart LR
    Moderator[Moderator] --> Native[Native Discord workflows]
    Moderator --> Migration[Migration manifest kit]
    Migration --> PublicPosts[Approved public summaries]
    Migration --> Site[Static searchable site]
    Migration --> Publisher[Destination-only Migration Bot]
    Publisher --> Replacement[Replacement Discord]
    Member[Accepted member] --> Bot[Optional Course Manager]
    Bot --> SQLite[(Minimal SQLite metadata)]
    Bot --> Discord[Allowlisted Discord actions]
    Native --> Manual[Documented manual fallback]
```

| System | Code area | System document |
| --- | --- | --- |
| Server creation | `creation/` | [Server system](server-creation.md) |
| Migration toolkit | `migration/` | [Migration kit](migration-kit.md) |
| Course Manager | `bots/course-manager/src/` | [Course Manager](course-manager.md) |
| Migration Bot | `bots/migration-bot/src/` | [Migration Bot](migration-bot.md) |
| Server branding | `branding/`, `scripts/generate_server_icon.py` | [Branding](branding.md) |
| Operations | `admin-maintenance/` | [Operations](operations.md) |

## Change map

- Server role/channel/category behavior: update `creation/blueprint.md`,
  `creation/permissions.md`, and the matching acceptance rows.
- Manifest schema or CLI behavior: update both migration pages.
- Migration publisher commands/storage/deployment: update both Migration Bot
  pages and the public-site/privacy behavior as applicable.
- Bot commands, storage, configuration, or deployment: update the matching
  bot pages and privacy/operations pages as applicable.
- Server icon or brand treatment: update the generator, generated assets, and
  branding system page together.
- Ownership, incidents, moderation, or retention: update the corresponding
  `admin-maintenance/` runbook.
