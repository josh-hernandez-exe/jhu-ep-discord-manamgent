# Offline migration toolkit

This package creates a deterministic, searchable public directory from
deliberately prepared resource entries. It never logs in to Discord, fetches
URLs, downloads messages, publishes content, or transfers members.

## Quickstart

From the repository root:

```bash
python -m migration validate migration/examples/demo.json
python -m migration render migration/examples/demo.json --out build/demo
python -m migration site migration/examples/conversation-demo.json \
  --out build/migration-site \
  --base-url https://example.org/community/
python -m migration diff migration/examples/demo.json migration/examples/demo-revised.json
```

`render` refuses a non-empty output directory. It writes public text posts plus
`coverage.private.json`; treat that count report as operator-only.

`site` renders only approved entries as script-free HTML, a sitemap, and
`robots.txt`. The operator supplies the final public HTTPS base URL. It escapes
all manifest text and never renders reviewer identities.

## Workflow

1. A moderator prepares a manifest with original summaries and verified public
   sources.
2. A second reviewer approves the entries.
3. `validate` runs offline and rejects unsafe placeholders, mentions, private
   destinations, invalid URLs, and oversized entries.
4. `render` produces stable plain-text posts and an index; `site` produces a
   public, Google-indexable version of the same approved summaries.
5. A human or the destination-only Migration Bot publishes the text in the
   replacement server.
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
5. Publish the rendered text manually or with the destination-only Migration
   Bot in the matching new program channel.

The new Discord server search finds the summary and keywords; the approved link
takes readers with the necessary legacy access to the original context. This
is a reference workflow, not an archive, transcript replay, or copy of member
messages. No bot or tool crawls, scrapes, or summarizes Discord conversations.

## Google indexing

Discord currently has a native Server Web Presence feature for Discoverable
Servers, but only the owner or an Administrator can enable it, and bots cannot
change it. Its Channel Messages mode can expose member-authored messages
publicly; private channels are excluded, but public channels are included by
default and search engines may retain cached copies after removal.

This project therefore treats native Web Presence as a separate human release
decision. The controlled indexing path is the static site generated from
reviewed `approved` entries. It contains original summaries, official links,
and approved legacy deep links—not transcripts or member names. See
[Migration Bot](../docs/systems/migration-bot.md) for the deployment boundary.

The manual `Publish approved migration guides` GitHub Pages workflow is
prepared for that site. It reads the reviewed approved-public manifest from
the protected `MIGRATION_PUBLIC_MANIFEST_JSON` environment secret and asks for
the final public HTTPS base URL at dispatch. The secret keeps live Discord
identifiers out of Git while the approved summaries are rendered for the
public site. Do not run it from a synthetic example or while the
repository/site release remains private.

See [schema.md](schema.md) and
[the migration system document](../docs/systems/migration-kit.md).
