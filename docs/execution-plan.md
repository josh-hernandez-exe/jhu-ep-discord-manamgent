# Execution plan

This is the current step-by-step plan and status record. It replaces stale
dated assumptions in the private planning material.

## 1. Establish control

- [x] Confirm the request to build an independent replacement.
- [x] Create a replacement server with an unofficial, student-and-alumni-run
  identity.
- [x] Send a seven-day, ten-use review invite only to the private legacy
  moderator discussion.
- [ ] Record acceptance of owner, two Admin backups, and at least two moderator
  operators.
- [x] Complete Discord's moderator-2FA requirement with the account holder.
- [ ] Re-evaluate inactive-owner transfer separately; silence alone is not proof
  of eligibility.

## 2. Build the native server

- [x] Create nine categories and the 37 fixed non-course child channels.
- [x] Create Admin, Moderator, Faculty, affiliation, 15 program, and Archive
  Access roles.
- [x] Create a verified pilot course channel from the legacy program inventory.
- [x] Enable Community with restricted rules and update channels.
- [x] Configure private Mod and read-only Archive/Start Here/Legacy boundaries.
- [x] Configure seven Onboarding defaults with five writable channels.
- [x] Add affiliation, program, and archive questions.
- [x] Add welcome text and four Server Guide tasks.
- [x] Enable mention-spam and suspected-spam AutoMod; retain all-member media
  filtering.
- [x] Remove the accidental placeholder role and place Admin above all
  governance roles.

## 3. Make the repository reproducible

- [x] Ignore private planning and local live identifiers.
- [x] Add Copilot guidance and Conventional Commit requirements.
- [x] Add server, permission, operation, privacy, and security documentation.
- [x] Implement and test the credential-free migration manifest toolkit.
- [x] Implement and test the self-hosted Course Manager.
- [x] Import a reviewed 325-course public EP catalogue with official source
  links, programs, and next-offered term; descriptions remain on those pages.
- [x] Add a two-request, moderator-only `#bot-admin` review path for genuinely
  new courses absent from the public catalogue.
- [x] Adopt one root uv workspace, lockfile, `.venv`, and Python 3.12 pin;
  deployable bots retain independent package manifests.
- [x] Align the development container with Python 3.12, pinned uv, the root
  `.venv`, and Docker Compose support.
- [x] Add GHCR image publishing and private/public homelab deployment docs.
- [x] Add CI and docs synchronization checks.
- [x] Add the official Johns Hopkins shield mark and a deterministic Discord
  composition generator sourced from the university brand package.
- [x] Split the implementation into focused Conventional Commits and push
  `main` to the private origin.
- [x] Validate both bots' Compose files in CI and publish their images to GHCR
  through multi-architecture workflows.
- [ ] Run the image on a host with Docker and a reviewed live configuration.

## 4. Seed useful content

- [x] Post welcome, rules, server guide, legacy-directory, and pilot course pins.
- [x] Configure forum tags, required-tag behavior, slowmode, guidelines, and
  pinned index posts.
- [x] Publish at least eight newly written resource summaries with official public
  sources and review dates.
- [x] Add a legacy-server route without copying private messages,
  attachments, avatars, or message history.
- [x] Add a manually curated `conversation-guide` schema for searchable
  summaries that point to the start of selected public legacy discussions.
- [x] Add an offline static-site renderer with indexable pages, sitemap, and
  `robots.txt` for approved guides.
- [x] Implement a separate destination-only **JHU EP Migration Bot** that
  previews and idempotently publishes approved guides without reading legacy
  Discord history.
- [ ] Populate approved program-channel backreferences after moderator review;
  the tooling intentionally does not scrape or summarize Discord history.
- [ ] Deploy the approved summary site only after a real public manifest,
  public base URL, repository release review, and Pages configuration.
- [x] Reword the live `course-requests` pinned guide from
  `creation/course-request-guide.md`: `/course request`, the two-request
  threshold, persistent restore, and approximate May/August/December archive
  targets.
- [x] Update the live server description/name to say `student-and-alumni-run`
  and make clear that faculty participation is welcome but not required.
- [ ] Test all links with a second existing legacy member and a newcomer.

## 5. Staffing and optional faculty participation

- [x] Create a restricted review invite with a named seven-day/ten-use limit
  and send it to the private moderator discussion.
- [ ] Obtain replies from existing moderators and complete their assignments.
- [ ] Invite willing faculty members for manual Faculty verification.
- Faculty participation is welcome but is not a launch gate.
- [ ] Assign at least two Admins and at least two Moderators.
- [ ] Run moderation and manual course archive/restore exercises with a backup
  operator.

## 6. Bot release

- [x] Choose and implement an autonomous, bot-owned course lifecycle with a
  manual fallback only for outages and repair.
- [x] Add gitignored local env templates for Course Manager and Migration Bot;
  verify the 2027-spring May 31 target and both package manifests offline.
- [x] Register the **JHU EP Course Manager** Discord application.
- [x] Create the separate **JHU EP Migration Bot** application for the
  replacement-server publisher, as reported by the account holder.
- [x] Keep all privileged Gateway intents disabled.
- [x] Upload the generated icon to the replacement server and both bot
  applications.
- [ ] Transfer the application into a Developer Team with a trusted backup
  maintainer after human review.
- [x] Configure Guild Install, `bot` + `applications.commands`, and the
  documented least-privilege permissions for both private owner-controlled
  applications.
- [ ] Keep production mutations disabled until the non-admin
  create/sync and complete inventory spike passes in a sandbox.
- [ ] Deploy only on an approved always-on host with encrypted backups and a
  second operator.
- [x] Fill the private bot tokens, role IDs, destination map, and course
  category IDs in mode-0600 gitignored local env files; validate both configs.
- [x] Start both bot processes locally against Discord, install both private
  apps into the replacement guild, and sync their guild commands.
- [ ] Replace the valid zero-entry local Migration manifest with reviewed
  approved entries before the publication drill.
- [ ] Configure the Migration Bot with one exact destination-channel map and a
  reviewed read-only manifest, then run the sandbox publish/update/repair drill.
- [ ] Rehearse restart recovery, an operation marked `needs_repair`, and a
  manual course operation with the bot offline.

## 7. Cutover

- [ ] Complete the live release sheet in `creation/acceptance.md`.
- [ ] Record a truthful old-server capability audit: post, pin, thread,
  overwrite, and invite permissions.
- [x] Complete a read-only audit of the private moderator discussion: server
  settings, channel creation/edit/deletion, invite creation, thread creation,
  and advanced overwrites are available. Pin Message is not available there.
- [ ] Audit the exact public legacy channels individually before any redirect
  or freeze.
- [ ] Review exact advance and cutover notices with a second moderator.
- [ ] Share a tested invite voluntarily; do not transfer member lists or use
  mass direct messages.
- [ ] Freeze only approved old public channels when authorized, with a scoped
  rollback record.
- [ ] Check access at +7, +30, and +90 days and review the program layout.

## Current blockers requiring humans

- Migration Bot has a valid zero-entry local manifest and exact destination
  mappings. A human-reviewed approved manifest is still required before any
  publication.
- Native Discord Web Presence cannot be changed by a bot. It requires an owner
  or Administrator and currently remains off until public/discovery/privacy
  review. Channel Messages must not be enabled by default for member
  discussion.
- Real Admin/Moderator/Faculty assignments require consent from named people.
- Public cutover needs exact date, reviewed message, tested invite, and a second
  moderator's approval.
- Old-server lock/redirect remains conditional on effective permissions.
- Bot tokens and hosting ownership must stay with trusted human operators.

## Verification completed

- 19 migration toolkit tests pass.
- 55 pytest tests pass across Course Manager and Migration Bot.
- The checked-in 325-course EP catalogue exactly reproduces from the reviewed
  public-browser export and preserves direct official description links.
- The **JHU EP Course Manager** application was created with no privileged
  Gateway intents enabled.
- The generated 512 by 512 official-shield Discord icon is reproducible from
  the pinned university brand assets and is uploaded to the replacement server
  and both applications.
- Both bots are installed in the replacement guild, authenticate from their
  private local env files, and remain connected to Discord Gateway while
  production course mutations stay disabled.
- Course Manager guild commands respond live in `#course-requests`: `/course
  info` returned the reviewed 535.610 catalogue data ephemerally, and
  `/archive access false` returned `(already set)` without changing the owner's
  roles.
- Migration Bot guild commands respond live in private `#bot-admin`: a
  synthetic `/migration preview` reached the expected ephemeral
  `ENTRY_NOT_FOUND` response against the intentional zero-entry manifest.
- Course Manager's live integration role is below Admin and Moderator and
  above Archive Access; both managed app roles have exactly their documented
  permission integers.
- GitHub CI and both Course Manager and Migration Bot GHCR image publication
  pass on `main`.
- Ruff and strict mypy pass for the bot.
- The offline migration CLI validates, renders, and diffs the synthetic demo.
- Documentation checks pass for the indexed Markdown map and relative links.
- The replacement server has Community, Onboarding, native safety, a pilot
  course, four configured forums, and eight substantive resource posts.
