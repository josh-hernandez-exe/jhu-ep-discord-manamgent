# Migration manifest schema

Schema version 1 is intentionally narrow.

## Top-level fields

| Field | Type | Rule |
| --- | --- | --- |
| `schema_version` | integer | Exactly `1` |
| `community_name` | string | 1-100 characters |
| `destinations` | string[] | Unique public Discord destination aliases |
| `source_allowlist` | string[] | HTTPS URL prefixes |
| `entries` | object[] | Stable resource records |

## Entry fields

Every entry includes:

| Field | Rule |
| --- | --- |
| `id` | Stable lowercase slug; unique |
| `kind` | `resource`, `directory`, `course-guide`, or `conversation-guide` |
| `audience` | Must be `public` |
| `destination` | Must be in the destination allowlist |
| `title` | Non-empty, at most 120 characters |
| `keywords` | 1-12 unique search terms |
| `summary` | Original summary, at most 1,600 characters |
| `official_sources` | At least one allowed HTTPS URL |
| `legacy_link` | Allowed HTTPS URL or `null` |
| `rights` | `newly-written`, `author-permission`, or `official-link` |
| `reviewed_by` | Required for approved entries; never rendered publicly |
| `reviewed_on` | `YYYY-MM-DD`; required for approved entries |
| `state` | `draft`, `approved`, or `withdrawn` |

Approved entries reject unresolved `<PLACEHOLDER>` values, Discord mentions,
private destination aliases, unknown fields, and final text over 2,000
characters. URL prefixes must match exactly at a path boundary.

Rendered Discord posts include the stable entry ID as a no-mention publication
marker. The Migration Bot uses the complete rendered text and a stored hash to
recover ambiguous sends without duplicating a guide.

Use `conversation-guide` for a manually selected, public legacy discussion.
The summary must be original and the `legacy_link` must point to the start of
the selected conversation. The tool never opens that link or mines its
messages.

## Publication ledger

The manifest intentionally contains no published Discord message link. Keep an
operator-only ledger outside Git when publication needs link, revision, and
withdrawal tracking.
