from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from migration.manifest import ManifestError, validate_manifest


EXAMPLE = Path(__file__).parents[1] / "examples" / "demo.json"


class ManifestValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_valid_example(self) -> None:
        validate_manifest(self.manifest)

    def test_duplicate_ids_are_rejected(self) -> None:
        self.manifest["entries"].append(copy.deepcopy(self.manifest["entries"][0]))
        with self.assertRaisesRegex(ManifestError, "duplicate entry id"):
            validate_manifest(self.manifest)

    def test_unresolved_approved_placeholder_is_rejected(self) -> None:
        self.manifest["entries"][0]["summary"] = "Use <OFFICIAL_SOURCE>."
        with self.assertRaisesRegex(ManifestError, "placeholder"):
            validate_manifest(self.manifest)

    def test_private_destination_is_rejected(self) -> None:
        self.manifest["destinations"][0] = "mod-private"
        self.manifest["entries"][0]["destination"] = "mod-private"
        with self.assertRaisesRegex(ManifestError, "private destination"):
            validate_manifest(self.manifest)

    def test_unallowlisted_url_is_rejected(self) -> None:
        self.manifest["entries"][0]["official_sources"] = ["https://example.com/"]
        with self.assertRaisesRegex(ManifestError, "source_allowlist"):
            validate_manifest(self.manifest)

    def test_mentions_are_rejected(self) -> None:
        self.manifest["entries"][0]["summary"] = "Ping @everyone for help."
        with self.assertRaisesRegex(ManifestError, "unsafe mention"):
            validate_manifest(self.manifest)

    def test_url_cannot_inject_mentions_or_controls(self) -> None:
        self.manifest["entries"][0]["official_sources"] = [
            "https://example.edu/resource\n@everyone"
        ]
        with self.assertRaisesRegex(ManifestError, "whitespace or controls"):
            validate_manifest(self.manifest)

    def test_impossible_review_date_is_rejected(self) -> None:
        self.manifest["entries"][0]["reviewed_on"] = "2026-99-99"
        with self.assertRaisesRegex(ManifestError, "real calendar date"):
            validate_manifest(self.manifest)

    def test_approved_entry_must_be_renderable(self) -> None:
        self.manifest["entries"][0]["summary"] = "x" * 1600
        self.manifest["entries"][0]["official_sources"] = [
            "https://example.edu/" + ("a" * 500)
        ]
        with self.assertRaisesRegex(ManifestError, "maximum is 2000"):
            validate_manifest(self.manifest)


if __name__ == "__main__":
    unittest.main()
