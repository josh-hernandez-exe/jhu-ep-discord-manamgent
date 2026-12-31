from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from migration.manifest import ManifestError, load_manifest
from migration.site import render_site

EXAMPLE = Path(__file__).parents[1] / "examples" / "conversation-demo.json"


class PublicSiteTests(unittest.TestCase):
    def test_approved_summary_is_indexable_without_reviewer_identity(self) -> None:
        manifest = load_manifest(EXAMPLE)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "site"
            pages = render_site(
                manifest,
                output,
                base_url="https://example.org/community/",
            )
            entry_html = (output / pages[0]).read_text(encoding="utf-8")
            robots = (output / "robots.txt").read_text(encoding="utf-8")
            sitemap = (output / "sitemap.xml").read_text(encoding="utf-8")

        self.assertIn("Systems capstone planning", entry_html)
        self.assertIn("Earlier community discussion", entry_html)
        self.assertIn('name="robots" content="index,follow"', entry_html)
        self.assertNotIn("reviewer-alias", entry_html)
        self.assertIn("Sitemap: https://example.org/community/sitemap.xml", robots)
        self.assertIn("entries/systems-capstone-planning-v1.html", sitemap)

    def test_site_escapes_summary_html_and_refuses_nonempty_output(self) -> None:
        manifest = load_manifest(EXAMPLE)
        manifest["entries"][0]["summary"] += " <script>alert(1)</script>"
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "site"
            render_site(manifest, output, base_url="https://example.org/")
            entry_html = next((output / "entries").iterdir()).read_text(encoding="utf-8")
            self.assertIn("&lt;script&gt;", entry_html)
            self.assertNotIn("<script>alert(1)</script>", entry_html)
            with self.assertRaisesRegex(ManifestError, "not empty"):
                render_site(manifest, output, base_url="https://example.org/")

    def test_site_requires_public_https_base_url(self) -> None:
        manifest = load_manifest(EXAMPLE)
        with (
            tempfile.TemporaryDirectory() as temporary,
            self.assertRaisesRegex(ManifestError, "HTTPS"),
        ):
            render_site(
                manifest,
                Path(temporary) / "site",
                base_url="http://example.org/",
            )


if __name__ == "__main__":
    unittest.main()
