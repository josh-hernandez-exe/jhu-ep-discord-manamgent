# Migration kit system

The migration package is a one-time, offline tool. It validates and renders
human-authored public entries without a Discord credential or network call.

```mermaid
flowchart LR
    Manifest[Approved JSON manifest] --> Validate[Offline validator]
    Validate --> Render[Deterministic renderer]
    Render --> Human[Human publication]
    Validate --> Site[Static public site]
    Validate --> Publisher[Destination-only Migration Bot]
    Manifest --> Diff[Stable ID diff]
    Diff --> Review[Reviewer]
```

## Safety contract

- only allowlisted HTTPS sources
- no private destination aliases
- no unresolved placeholders or Discord mentions
- no direct publication API or Discord credential
- no member, conversation, attachment, or webhook input
- stale output directories are never reused
- reviewer identities are not rendered into public posts

## Tests

`uv run --frozen python -m unittest discover -s migration/tests -v` covers
validation, 2,000-character output, deterministic text/HTML rendering,
non-empty output refusal, sitemap generation, HTML escaping, and stable
withdrawal diffs.

The separately deployed [Migration Bot](migration-bot.md) consumes this
validated manifest as its source of truth. It adds Discord publication
idempotency but does not crawl, fetch, or summarize Discord history.
