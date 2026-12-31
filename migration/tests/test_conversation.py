from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from migration.manifest import ManifestError, load_manifest, validate_manifest
from migration.render import render_manifest

EXAMPLE = Path(__file__).parents[1] / "examples" / "conversation-demo.json"


class ConversationReferenceTests(unittest.TestCase):
    def test_public_conversation_reference_is_searchable_without_scraping(self) -> None:
        manifest = load_manifest(EXAMPLE)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "rendered"
            counts = render_manifest(manifest, output)
            rendered = (output / "001-systems-capstone-planning-v1.txt").read_text(encoding="utf-8")
        self.assertEqual(counts["approved"], 1)
        self.assertIn("Systems capstone planning", rendered)
        self.assertIn("Migration guide ID: systems-capstone-planning-v1", rendered)
        self.assertIn("Search keywords: systems, capstone, planning, team", rendered)
        self.assertIn("Earlier community discussion", rendered)

    def test_conversation_reference_requires_legacy_link(self) -> None:
        manifest = load_manifest(EXAMPLE)
        entry = manifest["entries"][0]
        entry["legacy_link"] = None
        with self.assertRaisesRegex(ManifestError, "conversation-guide"):
            validate_manifest(manifest)


if __name__ == "__main__":
    unittest.main()
