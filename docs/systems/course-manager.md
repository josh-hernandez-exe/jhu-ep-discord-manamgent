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
- notify moderators after the configured threshold
- adopt an exact existing active or archived course channel in an approved
  category and resolve pending requests for that term
- toggle only the configured Archive Access role
- set an open term
- return a durable operation status

It cannot:

- create, archive, restore, move, or delete Discord channels
- read Message Content
- enumerate the whole member list
- replay or export history
- execute a term close
- operate in an unconfigured guild

The lifecycle planner provides deterministic manual-close previews and proves
the overlap, keep, hold, archived, and repair decisions before any future
mutation feature is enabled.

## Change obligations

Update this page, `bots/course-manager/README.md`, `OPERATIONS.md`, privacy
documentation, tests, and the execution plan whenever a command or mutation
boundary changes.
