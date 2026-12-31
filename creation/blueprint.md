# Server blueprint

## Identity

- Name: **JHU EP Community (unofficial, student-run)**
- Discovery: disabled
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

Use tags for `new`, `restore`, and `keep-active`, plus moderator status tags for
`approved`, `declined`, and `needs-info`.

Required fields:

- canonical course code
- official title and public source
- term
- reason for the request

No enrollment proof, student ID, or personal information is required.

## Native-first defaults

Discord Onboarding has exactly seven default channels: `welcome`, `rules`, plus
the five writable Community channels. Questions assign affiliation roles,
program channels, and optional Archive Access. The Server Guide contains tasks
for introductions, resources, rules, and course requests.
