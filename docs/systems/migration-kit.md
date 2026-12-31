# Migration kit system

The migration package is a one-time, offline tool. It validates and renders
human-authored public entries without a Discord credential or network call.

```mermaid
flowchart LR
    Manifest[Approved JSON manifest] --> Validate[Offline validator]
    Validate --> Render[Deterministic renderer]
    Render --> Human[Human publication]
    Manifest --> Diff[Stable ID diff]
    Diff --> Review[Reviewer]
```

## Safety contract

- only allowlisted HTTPS sources
- no private destination aliases
- no unresolved placeholders or Discord mentions
- no direct publication API
- no member, conversation, attachment, or webhook input
- stale output directories are never reused
- reviewer identities are not rendered into public posts

## Tests

`uv run --frozen python -m unittest discover -s migration/tests -v` covers validation, 2,000
character output, deterministic rendering, non-empty output refusal, and stable
withdrawal diffs.
