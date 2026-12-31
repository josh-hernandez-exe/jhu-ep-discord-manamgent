# Migration Bot privacy statement

Migration Bot processes only destination guild, role, channel, approved entry,
publication, operator, and operation identifiers required for its commands.

The bot:

- does not connect to the legacy server
- does not read or retain Discord message history
- does not subscribe to Message Content intent
- does not receive member lists or message attachments
- posts only approved manifest text and allowed public links

SQLite stores message IDs, content hashes, destination mappings, state, and
operator IDs for recovery. Operator IDs are removed after 180 days.
The approved manifest and public publication remain while authorized.

Removal and correction happen through moderation. Update the manifest, rerun
validation, and republish approved revisions to update the bot-authored
message. Mark the entry `withdrawn` and run `/migration withdraw` to replace
its prior Discord publication with a neutral notice. The static public site
must be rebuilt after withdrawal.
