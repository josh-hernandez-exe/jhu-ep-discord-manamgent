# Offline migration toolkit

This package creates a deterministic, searchable public directory from
deliberately prepared resource entries. It never logs in to Discord, fetches
URLs, downloads messages, publishes content, or transfers members.

## Quickstart

From the repository root:

```bash
python -m migration validate migration/examples/demo.json
python -m migration render migration/examples/demo.json --out build/demo
python -m migration diff migration/examples/demo.json migration/examples/demo-revised.json
```

`render` refuses a non-empty output directory. It writes public text posts plus
`coverage.private.json`; treat that count report as operator-only.

## Workflow

1. A moderator prepares a manifest with original summaries and verified public
   sources.
2. A second reviewer approves the entries.
3. `validate` runs offline and rejects unsafe placeholders, mentions, private
   destinations, invalid URLs, and oversized entries.
4. `render` produces stable plain-text posts and an index.
5. A human publishes or edits the posts manually.
6. `diff` identifies additions, changes, withdrawals, and unchanged IDs.

The validator cannot prove rights, link access, or factual accuracy. It makes
unsafe input fail visibly; reviewers remain accountable for the content.

## Public legacy conversation backreferences

For a high-value ongoing conversation in an approved public legacy program
channel, a moderator can prepare a `conversation-guide` entry:

1. Open the original conversation manually and copy the link to its first
   relevant message.
2. Write a concise original summary of the durable takeaway.
3. Record search keywords, the intended new destination, and a review date.
4. Validate and render the entry offline.
5. Publish the rendered text manually in the matching new program channel.

The new Discord server search finds the summary and keywords; the approved link
takes readers with the necessary legacy access to the original context. This
is a reference workflow, not an archive, transcript replay, or copy of member
messages. No bot or tool crawls, scrapes, or summarizes Discord conversations.

See [schema.md](schema.md) and
[the migration system document](../docs/systems/migration-kit.md).
