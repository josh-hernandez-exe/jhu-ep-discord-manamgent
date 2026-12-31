from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from migration.manifest import load_manifest
from migration.render import render_manifest


EXAMPLE = Path(__file__).parents[1] / "examples" / "demo.json"


class DemoTests(unittest.TestCase):
    def test_offline_demo_runs_end_to_end(self) -> None:
        manifest = load_manifest(EXAMPLE)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "rendered"
            counts = render_manifest(manifest, output)
            self.assertEqual(counts["approved"], 1)
            self.assertTrue((output / "index.txt").is_file())
            self.assertTrue((output / "coverage.private.json").is_file())


if __name__ == "__main__":
    unittest.main()
