# Server blueprint

## Identity

- Name: **JHU EP Community (unofficial, student-and-alumni-run)**
- Discovery: disabled until a public/privacy release review; approved migration
  summaries use the separate static site for controlled search indexing
- Monetization: disabled
- Verification: Medium
- Public media filter: all members
- Default notifications: mentions only
- No official JHU logo or claim of university endorsement

## Category and channel inventory

| Category | Channels |
| --- | --- |
| Start Here | `welcome`, `rules`, `announcements`, `server-guide` |
| Community | `general`, `introductions`, `off-topic`, `alumni`, `news` |
| Resources and Careers | forums: `jhu-resources`, `jobs-and-careers`, `suggestions`, `course-requests` |
| Programs | 14 legacy program names plus `other-programs` |
| Courses - Active | One persistent channel per approved course |
| Courses - Archive | Archived course channels, hidden and read-only |
| Voice | General, Study Room 1, Study Room 2 |
| Mod | `mod-chat`, `mod-queue`, `mod-log`, `bot-admin`, `community-updates` |
| Legacy | `legacy-server-archive` |

The launch count is 9 categories, 37 fixed non-course children, and one pilot
course channel. Archived and active course channels share a persistent channel
ID; a term close moves and synchronizes the channel rather than deleting it.

## Role model

| Role | Purpose |
| --- | --- |
| Admin | Trusted backup administrators; Administrator permission |
| Moderator | Human moderation without global server or role management |
| Faculty | Manually verified cosmetic label |
| Student, Alumni, Prospective | Self-selected affiliation labels |
| `Program: ...` | One cosmetic role per program |
| Archive Access | Optional access to read-only archived course channels |
| Course Manager | Bot role, installed only after a separate release review |
| `@everyone` | Baseline accepted-member access |

The owner remains one personal account with 2FA and a planned manual transfer
procedure. Faculty status alone never grants moderation powers.

## Forum posting templates

### Jobs and careers

Use tags for `job`, `internship`, `research`, `career-question`,
`resume-review`, `interview`, and `resource`. A job post includes:

- title and organization
- location or remote status
- source link
- expiry date
- poster affiliation

Faculty lab and mentored-project opportunities use the `research` tag.

### Course requests

Run `/course request` in this forum. The bot records demand and automatically
acts after two distinct eligible requests. The forum tags support `new`,
`restore`, and `keep-active`; moderator status is used only for an exceptional
`/course policy` hold or invalid catalogue request. Tags organize the forum;
the slash command, not a moderator reply or tag alone, is the action trigger.

See the [course request guide](course-request-guide.md) for the exact member
facing wording.

Enter a reviewed canonical course code. The bot resolves the title and public
source from the 325-course repository catalogue and uses the configured
current term. If the code is genuinely new and absent from the public EP course
site, include its official title. Two eligible requests will send one private
review alert to `#bot-admin`; a Moderator can verify it in SIS/EP and approve
or reject it without exposing authenticated SIS content publicly.

No enrollment proof, student ID, or personal information is required. Routine
creation and restoration do not depend on a moderator replying. Course
channels are persistent rather than semester-specific. Near the end of May,
August, and December, the bot evaluates all active managed courses for
archival; the operator may move the planned date around the academic calendar.
An archived course restores with the same channel ID and history when it is
requested again.

### Migration guides

The separate Migration Bot does not read or copy the legacy server. A human
curator prepares an original, reviewed `conversation-guide` manifest with a
link to the first relevant legacy message. Admins and Moderators preview and
publish the guide from private `#bot-admin` into an explicitly mapped public
program channel. Routine messages remain excluded from the bot's inputs.

## Native-first defaults

Discord Onboarding has exactly seven default channels: `welcome`, `rules`, plus
the five writable Community channels. Questions assign affiliation roles,
program channels, and optional Archive Access. The Server Guide contains tasks
for introductions, resources, rules, and course requests.
