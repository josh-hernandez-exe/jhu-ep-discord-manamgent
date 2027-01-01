# Bot interaction flows

Course Manager and Migration Bot use slash commands rather than a free-form
Message Content listener. The bots therefore do not watch ordinary
conversation or infer a request from a forum message.

## Member flows

| Audience | Expected interaction | Result |
| --- | --- | --- |
| Pending or unaccepted member | Any bot command | Refused until the member is accepted by Rules Screening/Onboarding |
| Accepted Student or Alumni | `/course info <code>` | Ephemeral catalogue/title/source and visible channel status |
| Accepted Student or Alumni | `/course request <code>` in `#course-requests` | Durable term request; duplicate requests are idempotent |
| Accepted Prospective member | Same member course/archive commands | Same eligibility after acceptance |
| Accepted Faculty/staff | Same member commands | Same as any accepted member unless separately assigned Moderator/Admin |
| Bot or timed-out member | Member command | Refused |
| Any accepted member | `/archive access <enabled>` | Only the configured Archive Access role is added/removed |

Faculty participation is optional and cosmetic by default. A faculty member
must be separately appointed Moderator or Admin before gaining operator
commands; the Faculty role itself grants none.

## Course request outcomes

| Existing state | Eligible requests | Outcome |
| --- | ---: | --- |
| Active, in catalogue | 1 | Associate the current term and return the visible channel link |
| Archived, in catalogue | 2 | Restore the same channel ID and history into Active |
| Missing, in catalogue | 2 | Create a hidden channel, sync into an approved Active category, verify it, and register it |
| Missing, not in reviewed catalogue | 2 | Send one private `#bot-admin` alert; no promised review time |

The request count is per accepted, non-bot human/course/current term/request
kind. A member cannot manufacture demand with repeated requests. A request
increases no privilege and sends no raw message content to the operator.

## Term close

The bot checks due terms every 15 minutes. It evaluates all active managed
course channels, not only channels requested since the last term:

- courses needed by another open term remain active;
- `keep-active` remains active;
- moderation hold or `needs_repair` blocks and alerts;
- eligible active courses move to Archive while preserving ID/history;
- a later two-request action restores the same channel.

Default planning targets are around May 31, August 31, and December 31.
Operators can adjust a specific date; the dates are not a member-facing service
promise.

## Moderator/Admin flows

Operator commands require the configured role and private `#bot-admin`:

- `/course adopt`: reconcile an exact manually created channel;
- `/course approve` / `/course reject`: handle one unlisted catalogue course;
- `/course policy`: set `keep-active`, hold, or clear;
- `/term set`: select an open term and its optional archive target;
- `/ops status`: inspect a Course Manager repair UUID;
- `/migration preview`, `/migration publish`, `/migration withdraw`, and
  `/migration status`: operate only on an approved manifest entry.

Migration Bot never reads the legacy server and never runs for ordinary member
commands. Members only read the bot's approved destination posts.

## Failure and recovery

- A refused command is ephemeral and uses no mass mention.
- A Discord mutation with an ambiguous or failed response is `needs_repair`.
- A duplicate request or publication operation does not duplicate a channel or
  message.
- The manual fallback is for outages and repair, not the routine course-request
  queue.
