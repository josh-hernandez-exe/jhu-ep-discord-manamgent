# Term and course operations

## Automated request workflow

1. A member runs `/course request` in `course-requests` with a reviewed
   catalogue code.
2. The bot records one request per member, course, term, and request kind.
3. If a course is active, the bot associates the current term and links it.
4. If a course is archived, two distinct eligible requests restore the same
   channel and history into the Active category.
5. If a catalogue course is missing, two distinct eligible requests create one
   hidden channel, sync it into an approved Active category, verify it, and
   post the lifecycle notice.
6. The bot records a durable operation ID. Volunteers do not approve routine
   creation or restoration.

For a genuinely new code absent from the 325-course public catalogue, the
requester includes the official title. The first request records durable
intent; the second eligible request sends one no-mention alert to private
`#bot-admin`. A Moderator verifies the course in an authenticated JHU source,
then runs `/course approve` or `/course reject` in that channel. Approval adds a
durable catalogue exception and, when threshold demand is already present,
creates the channel immediately. Rejection closes the current term's pending
requests without granting a channel.

The request threshold limits unused-channel growth. A Moderator can use
`/course policy` for an exceptional `keep-active` or `hold`, and `clear` it when
resolved. Routine requests do not depend on that role.

## Automated term close

Each open term has an explicit official end date. The bot checks due terms every
15 minutes:

1. A course needed by another open term remains active.
2. A course marked `keep` remains active.
3. A course on moderation hold or marked `needs_repair` blocks the close and
   creates a bot-admin repair notice.
4. Eligible active courses move to Courses - Archive and synchronize the
   read-only permission template.
5. The bot verifies the destination category, retains the same channel ID and
   history, and records the result.
6. The term closes only when every eligible course has a verified outcome.

## Emergency manual fallback

If the bot is offline or a repair remains unresolved, a Moderator may perform
the same scoped move and synchronize permissions. The restored workflow must be
registered with `/course adopt` as `active` or `archived` after recovery; the
bot never guesses a channel by name.
