from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from migration.manifest import ManifestError
from migration.render import public_post, render_manifest


EXAMPLE = Path(__file__).parents[1] / "examples" / "demo.json"


class RenderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_render_is_deterministic_and_excludes_reviewer_name(self) -> None:
        with tempfile.TemporaryDirectory() as first_dir:
            first = Path(first_dir) / "out"
            counts = render_manifest(self.manifest, first)
            first_text = (first / "001-registration-guide-v1.txt").read_text(
                encoding="utf-8"
            )
            self.assertEqual(counts["approved"], 1)
            self.assertNotIn("reviewer-alias", first_text)

        with tempfile.TemporaryDirectory() as second_dir:
            second = Path(second_dir) / "out"
            render_manifest(self.manifest, second)
            second_text = (
                second / "001-registration-guide-v1.txt"
            ).read_text(encoding="utf-8")
            self.assertEqual(first_text, second_text)

    def test_nonempty_output_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            (output / "stale.txt").write_text("stale", encoding="utf-8")
            with self.assertRaisesRegex(ManifestError, "not empty"):
                render_manifest(self.manifest, output)

    def test_post_over_2000_characters_is_refused(self) -> None:
        entry = self.manifest["entries"][0]
        entry["summary"] = "x" * 1900
        with self.assertRaisesRegex(ManifestError, "maximum is 2000"):
            public_post(entry)


if __name__ == "__main__":
    unittest.main()
