from __future__ import annotations

import json
import unittest
from pathlib import Path

from migration.diff import diff_manifests


EXAMPLES = Path(__file__).parents[1] / "examples"


class DiffTests(unittest.TestCase):
    def test_reports_stable_addition_and_withdrawal(self) -> None:
        before = json.loads((EXAMPLES / "demo.json").read_text(encoding="utf-8"))
        after = json.loads(
            (EXAMPLES / "demo-revised.json").read_text(encoding="utf-8")
        )
        result = diff_manifests(before, after)
        self.assertEqual(result["added"], ["advising-guide-v1"])
        self.assertEqual(result["withdrawn"], ["registration-guide-v1"])
        self.assertEqual(result["removed"], [])


if __name__ == "__main__":
    unittest.main()
