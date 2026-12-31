# Server creation system

The Discord server is an operational surface, not application code. Its source
of truth is the public blueprint plus a private live configuration ledger.

The server works without every bot. Native Onboarding, Rules Screening,
AutoMod, Audit Log, forums, voice, and category permissions form the launch
system. The bot may add convenience later, but disabling it must leave manual
course requests, archive/restore, moderation, and reporting functional.

Key system properties:

- private Mod and Archive boundaries
- read-only operational and legacy channels
- persistent course channel identity
- cosmetic role separation from staff capability
- seven onboarding defaults, including five writable channels
- no private historical conversation data in the new server

See [creation/blueprint.md](../../creation/blueprint.md) and
[creation/acceptance.md](../../creation/acceptance.md).
