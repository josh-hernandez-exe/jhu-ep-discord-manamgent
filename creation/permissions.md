# Permission boundaries

## Role permissions

### Admin

Administrators are the recovery and escalation layer. They may bypass normal
channel restrictions, manage server integrations, and revoke invites. Do not
use shared accounts.

### Moderator

Moderators may:

- manage messages and threads
- pin messages
- time out, kick, or ban members
- manage nicknames
- view the audit log
- move, mute, and deafen voice participants
- participate in the private Mod category

Moderators do not receive global Manage Server, Manage Roles, or Administrator.
Course category management is scoped and reviewed before any bot release.

### Faculty and cosmetic roles

Faculty, affiliation, and program roles carry no moderation privileges. Faculty
is assigned manually after a known institutional contact or public-directory
review. No identity documents are collected.

## Category permissions

| Category | Ordinary member | Archive Access | Moderator |
| --- | --- | --- | --- |
| Start Here | View/read; no send, threads, reactions, or external apps | Same | May publish and pin |
| Community | View/send/reply/react | Same | Moderates |
| Resources and Careers | Create forum posts and reply; status tags reserved | Same | Moderates and closes posts |
| Programs | View/send/reply/react | Same | Moderates |
| Courses - Active | View/send/public threads/reply/react | Same | Course-scoped moderation |
| Courses - Archive | Not visible | View and read only | View, send, and lifecycle management |
| Voice | Connect, speak, video, voice text | Same | Move/mute/deafen |
| Mod | Not visible | Not visible | View/send/manage content |
| Legacy | View/read only | Same | May update the directory |

## Permission verification rules

- Use real non-admin identities; a role preview is not sufficient.
- `@everyone` includes pending members. Rules Screening, role assignment, and
  identity are separate controls.
- Read-only is not immutable. Existing authors may still edit or delete their
  own messages, and existing reactions can remain usable.
- Moving a channel preserves its ID and history but may preserve unsafe
  overwrites when it is not synchronized. Always sync and retest.
- A bot gets no Administrator, Manage Server, Manage Webhooks, Kick/Ban, mass
  mention, or message logging permissions.
- Discord Server Web Presence is owner/Administrator-only and cannot be
  delegated to a bot. It remains disabled until a public-release and privacy
  review selects exact public channels; Channel Messages is not a bot
  permission and is never implied by installing a bot.
