# Privacy and retention

## Data minimization

The Course Manager stores only operational metadata needed for course requests:

- guild, course, channel, role, term, and operation identifiers
- request state and UTC timestamps
- quota facts for the active request window
- bounded audit reasons and bot-generated notices

It does not store message content, student IDs, emails, enrollment records,
grades, resumes, or a member profile database.

The Migration Bot stores only publication state: manifest entry IDs, content
hashes, mapped destination channel IDs, its own message IDs, operation state,
and bounded operator IDs. It does not read or retain legacy Discord messages.

## Retention

| Record type | Proposed maximum |
| --- | --- |
| Resolved course requests | 90 days |
| Resolved audit and operation metadata | 180 days |
| Course-term actor identifiers | 180 days, then remove |
| Unresolved repair evidence | Keep only while required for recovery |
| Migration publication operator identifiers | 180 days, then remove |

Earlier deletion requests win. Backups must age out deleted records and must
not reintroduce them during restoration.

## Privacy channels

Publish the bot data-use statement in the installation listing and repository.
Members may request correction or deletion through a named moderation contact.
The contact method is configured outside Git.

Discord Web Presence is a separate public-indexing feature and is not controlled
by either bot. Keep Channel Summaries and Channel Messages off until an owner or
Administrator reviews Discoverability, public channels, member privacy
settings, and search-engine caching. The curated static site remains the
controlled indexing surface for approved migration summaries.

## Storage and backups

- encrypt live and backup storage
- keep backup keys separate from the data
- use SQLite online backup rather than copying a live database file
- test restore offline before every release
- never restore production IDs into a sandbox that can mutate production
