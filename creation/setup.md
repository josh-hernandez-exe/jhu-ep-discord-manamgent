# Setup runbook

## Build order

1. Create the server from a personal account and name it clearly as
   unofficial and student-and-alumni-run.
2. Create Admin, Moderator, Faculty, affiliation, 15 program, and Archive
   Access roles.
3. Set role permissions before inviting reviewers.
4. Create the nine category shells.
5. Create ordinary channels and voice rooms.
6. Enable Community with `rules` as the rules channel and the private
   `community-updates` channel as the update destination.
7. Create Announcement and Forum channel types, forum tags, and guide posts.
8. Configure Rules Screening, Onboarding, AutoMod, verification, and default
   notifications.
9. Apply read-only, private, and archive permissions at category boundaries.
10. Post the reviewed welcome, rules, server guide, legacy directory, and
    forum index posts.
11. Run every check in [acceptance.md](acceptance.md) before sharing an invite.

## Onboarding contract

Default channels:

1. `welcome`
2. `rules`
3. `general`
4. `introductions`
5. `off-topic`
6. `alumni`
7. `news`

Questions:

1. Required single choice: Student, Alumni, Prospective, or Faculty/staff.
2. Optional multi-select: one or more EP programs.
3. Optional single choice: show or hide archived course channels.

Faculty/staff does not receive the Faculty role automatically. A moderator
verifies that label separately.

## AutoMod baseline

- Block mention spam.
- Block suspected spam content.
- Keep all-member explicit media filtering enabled.
- Keep preset slur/sexual-content filters under review; do not enable broad
  homework-help terms that would block legitimate academic discussion.
- Send private alerts only to the restricted moderation log.
- Do not automate academic-integrity escalation or timeouts without review.

## Invite policy

Keep the server private until the release checks pass. A named Admin manages
invite creation and revocation. Record the invite expiry and replacement owner
outside Git.
