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

See [schema.md](schema.md) and
[the migration system document](../docs/systems/migration-kit.md).
