import unittest
from datetime import date
from pathlib import Path
import json
import tempfile

from scripts import build_publish_copy


class BuildPublishCopyTests(unittest.TestCase):
    def test_build_publish_payload_contains_titles_body_and_tags(self):
        repos = [
            {"name": "mvanhorn/last30days-skill"},
            {"name": "harry0703/MoneyPrinterTurbo"},
            {"name": "obra/superpowers"},
            {"name": "roboflow/supervision"},
            {"name": "soxoj/maigret"},
        ]

        payload = build_publish_copy.build_publish_payload(
            target_date=date(2026, 6, 11),
            repos=repos,
        )

        self.assertEqual(payload["date"], "2026-06-11")
        self.assertGreaterEqual(len(payload["titles"]), 3)
        self.assertIn("GitHub", payload["recommended_title"])
        self.assertIn("mvanhorn/last30days-skill", payload["body"])
        self.assertIn("#GitHub", payload["tags"])

    def test_save_payload_to_path_writes_json_file(self):
        payload = {
            "date": "2026-06-11",
            "titles": ["a", "b", "c"],
            "recommended_title": "a",
            "body": "body",
            "tags": ["#GitHub"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "publish_2026-06-11.json"
            written = build_publish_copy.save_payload_to_path(path, payload)
            self.assertEqual(written, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["recommended_title"], "a")


if __name__ == "__main__":
    unittest.main()
