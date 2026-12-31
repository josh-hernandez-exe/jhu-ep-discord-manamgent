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
- create or restore a course after the configured distinct-request threshold
- adopt an exact existing active or archived course channel in an approved
  category and resolve pending requests for that term
- set or clear an exceptional keep/hold policy for a registered course
- toggle only the configured Archive Access role
- set an open term
- return a durable operation status
- create a course automatically after two eligible requests
- restore an archived course automatically after two eligible requests
- archive eligible courses at the configured term end without a volunteer
  approval queue

It cannot:

- delete Discord channels or message history
- read Message Content
- enumerate the whole member list
- replay or export history
- operate in an unconfigured guild

The lifecycle planner provides deterministic close previews for overlap, keep,
hold, archived, and repair decisions. The adapter then executes only
allowlisted category moves or creates and verifies the observed category.

## Change obligations

Update this page, `bots/course-manager/README.md`, `OPERATIONS.md`, privacy
documentation, tests, and the execution plan whenever a command or mutation
boundary changes.
