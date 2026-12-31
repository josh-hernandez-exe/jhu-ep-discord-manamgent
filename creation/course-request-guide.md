# Course requests

Use `/course request` in `#course-requests` with a course code from the
[official EP course directory](https://ep.jhu.edu/courses/). The bot resolves
the title and source; it does not require enrollment proof, a student ID, or a
moderator reply.

## What happens

1. The first request records your interest for the current term.
2. When **two distinct, eligible community members** request the same course,
   the bot acts automatically:
   - active course: links the existing channel and associates the current term;
   - archived course: restores the **same channel**, ID, and message history;
   - missing catalogue course: creates one persistent course channel.
3. Course channels are not named for a semester. One course keeps one channel
   across terms.
4. Near the end of each term, the bot evaluates all active managed course
   channels for archival. Its default planning targets are roughly the end of
   May for spring, the end of August for summer, and the end of December for
   fall. Operators may adjust a specific date around the academic calendar; these
   dates are guidance, not a service guarantee.

Forum tags and prose do not create a channel. The `/course request` slash
command is the action trigger.

## New course not listed on the EP site

If a course is genuinely new and absent from the public EP catalogue, include
the official title in the command. The second eligible request sends one
private review alert to the moderation bot channel. A Moderator can verify and
approve or reject the exception there. This is best-effort human review and
does not carry a promised response time.

## What is not needed

- No volunteer approval for a normal catalogue course.
- No duplicate channel for the next semester.
- No personal enrollment data.
- No expectation that faculty must participate for the server or course
  request workflow to function.
