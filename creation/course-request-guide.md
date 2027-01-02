Course requests

Use `/course request` in `#course-requests` with a course code from the official EP course directory: https://ep.jhu.edu/courses/. The bot resolves the title and source. No enrollment proof, student ID, or moderator reply is required.

How it works

1. Your first request records interest in the course for the current term.
2. When two distinct, eligible community members request the same course, the bot acts automatically.
   - Active course: link the existing channel and associate the current term.
   - Archived course: restore the same channel, ID, and message history.
   - Missing catalogue course: create one persistent course channel.
3. Course channels are persistent. The same course keeps the same channel across terms.
4. Near the end of each term, the bot evaluates active managed course channels for archival. Its planning targets are around the end of May for spring, August for summer, and December for fall. Operators may adjust a date for the academic calendar; these are guidance, not service guarantees.

Forum tags and prose do not create a channel. The `/course request` command is the action trigger.

New course not listed on the EP site

If a course is genuinely new and absent from the public EP catalogue, include its official title in the command. The second eligible request sends one private review alert to the moderation bot channel. A Moderator can verify and approve or reject the exception. This is best-effort review and has no promised response time.

You do not need

- Volunteer approval for a normal catalogue course.
- A duplicate channel for the next semester.
- Personal enrollment data.
- Faculty participation for the server or course-request workflow to function.
