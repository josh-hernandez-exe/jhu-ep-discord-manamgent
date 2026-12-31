"""Static, indexable site rendering for approved migration summaries."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .manifest import ManifestError, validate_manifest


def render_site(
    manifest: dict[str, Any],
    output_dir: str | Path,
    *,
    base_url: str,
) -> list[str]:
    """Render approved entries to a clean, script-free public website."""
    validate_manifest(manifest)
    normalized_base = _base_url(base_url)
    approved = sorted(
        (entry for entry in manifest["entries"] if entry["state"] == "approved"),
        key=lambda entry: entry["id"],
    )
    output = Path(output_dir)
    if output.exists() and any(output.iterdir()):
        raise ManifestError(f"output directory is not empty: {output}")
    output.mkdir(parents=True, exist_ok=True)
    entries_dir = output / "entries"
    entries_dir.mkdir()

    pages: list[str] = []
    cards: list[str] = []
    for entry in approved:
        filename = f"entries/{entry['id']}.html"
        pages.append(filename)
        (output / filename).write_text(
            _entry_page(entry, base_url=normalized_base, manifest=manifest),
            encoding="utf-8",
        )
        cards.append(_index_card(entry, filename))

    (output / "index.html").write_text(
        _index_page(manifest, cards, base_url=normalized_base), encoding="utf-8"
    )
    (output / "sitemap.xml").write_text(
        _sitemap(approved, base_url=normalized_base), encoding="utf-8"
    )
    (output / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {normalized_base}sitemap.xml\n",
        encoding="utf-8",
    )
    return pages


def _base_url(value: str) -> str:
    text = value.strip()
    parsed = urlparse(text)
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ManifestError("base_url must be an HTTPS URL without credentials or query")
    return text.rstrip("/") + "/"


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def _index_card(entry: dict[str, Any], filename: str) -> str:
    keywords = ", ".join(str(item) for item in entry["keywords"])
    return f"""
        <article class="card">
          <p class="eyebrow">{_escape(entry["kind"])} · {_escape(entry["destination"])}</p>
          <h2><a href="{_escape(filename)}">{_escape(entry["title"])}</a></h2>
          <p>{_escape(entry["summary"])}</p>
          <p class="meta">
            Keywords: {_escape(keywords)} · Reviewed {_escape(entry["reviewed_on"])}
          </p>
        </article>"""


def _index_page(manifest: dict[str, Any], cards: list[str], *, base_url: str) -> str:
    name = _escape(manifest["community_name"])
    canonical = f"{base_url}"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="index,follow">
  <meta name="description" content="Searchable, newly written community summaries for {name}.">
  <link rel="canonical" href="{_escape(canonical)}">
  <title>{name} · Community reference guides</title>
  {_styles()}
</head>
<body>
  <header>
    <p class="eyebrow">Unofficial student-and-alumni-run community</p>
    <h1>{name} reference guides</h1>
    <p>These are original public summaries. They are not imported Discord transcripts.</p>
  </header>
  <main class="grid">
    {"".join(cards) if cards else "<p>No approved guides are published yet.</p>"}
  </main>
  <footer>Corrections or removal requests: contact a community moderator.</footer>
</body>
</html>
"""


def _entry_page(entry: dict[str, Any], *, base_url: str, manifest: dict[str, Any]) -> str:
    community = _escape(manifest["community_name"])
    title = _escape(entry["title"])
    canonical = f"{base_url}entries/{entry['id']}.html"
    keywords = ", ".join(str(item) for item in entry["keywords"])
    official_sources = "\n".join(
        f'          <li><a href="{_escape(source)}">{_escape(source)}</a></li>'
        for source in entry["official_sources"]
    )
    legacy = ""
    if entry["legacy_link"]:
        legacy = f"""
      <section>
        <h2>Earlier community discussion</h2>
        <p><a href="{_escape(entry["legacy_link"])}">Open the original discussion</a></p>
        <p class="meta">
          Access still requires the original Discord server membership and channel permissions.
        </p>
      </section>"""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="index,follow">
  <meta name="keywords" content="{_escape(keywords)}">
  <meta name="description" content="{_escape(entry["summary"])}">
  <link rel="canonical" href="{_escape(canonical)}">
  <title>{title} · {community}</title>
  {_styles()}
</head>
<body>
  <nav><a href="../index.html">← All reference guides</a></nav>
  <main>
    <article>
      <p class="eyebrow">{_escape(entry["kind"])} · {_escape(entry["destination"])}</p>
      <h1>{title}</h1>
      <p class="meta">
        Reviewed {_escape(entry["reviewed_on"])} · Search keywords: {_escape(keywords)}
      </p>
      <p>{_escape(entry["summary"])}</p>
      <section>
        <h2>Official sources</h2>
        <ul>
{official_sources}
        </ul>
      </section>
{legacy}
      <p class="notice">Newly written public summary, not imported chat history.</p>
    </article>
  </main>
  <footer>Corrections or removal requests: contact a community moderator.</footer>
</body>
</html>
"""


def _sitemap(entries: list[dict[str, Any]], *, base_url: str) -> str:
    pages = [
        f"  <url><loc>{_escape(base_url)}</loc></url>",
        *(
            (
                f"  <url><loc>{_escape(base_url)}entries/{entry['id']}.html</loc>"
                f"<lastmod>{_escape(entry['reviewed_on'])}</lastmod></url>"
            )
            for entry in entries
        ),
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(pages)
        + "\n</urlset>\n"
    )


def _styles() -> str:
    return """<style>
    :root { color-scheme: light; --blue: #002d72; --spirit: #68ace5; --ink: #1f2937; }
    * { box-sizing: border-box; }
    body { margin: 0 auto; max-width: 72rem; padding: 2rem; color: var(--ink);
           font: 1rem/1.6 system-ui, sans-serif; background: #fff; }
    header, main, footer, nav { margin-block: 1.5rem; }
    h1, h2 { color: var(--blue); line-height: 1.15; }
    a { color: var(--blue); text-underline-offset: .15em; }
    .eyebrow, .meta, footer { color: #4b5563; font-size: .9rem; }
    .eyebrow { color: var(--blue); font-weight: 700; letter-spacing: .04em; }
    .grid { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr)); }
    .card { border: 1px solid #cbd5e1; border-top: .35rem solid var(--spirit);
            border-radius: .6rem; padding: 1rem 1.25rem; }
    .notice { border-left: .3rem solid var(--spirit); padding-left: .8rem; }
    @media (prefers-color-scheme: dark) {
      body { background: #111827; color: #e5e7eb; }
      h1, h2, a, .eyebrow { color: #68ace5; }
      .meta, footer { color: #cbd5e1; }
    }
  </style>"""
