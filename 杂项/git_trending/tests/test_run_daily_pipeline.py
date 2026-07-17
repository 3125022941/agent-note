import unittest

from scripts import run_daily_pipeline


class RunDailyPipelineTests(unittest.TestCase):
    def test_merge_module_status_preserves_partial_outputs(self):
        base = {"steps": {}, "outputs": {}, "warnings": [], "errors": []}
        module = {
            "steps": {"social_cards": {"success": False}},
            "outputs": {"markdown": "asset/trending_2026-06-11.md"},
            "warnings": ["validator warnings present"],
            "errors": ["screenshot capture failed"],
        }

        merged = run_daily_pipeline.merge_module_status(base, module)

        self.assertEqual(merged["outputs"]["markdown"], "asset/trending_2026-06-11.md")
        self.assertIn("validator warnings present", merged["warnings"])
        self.assertIn("screenshot capture failed", merged["errors"])

    def test_build_final_status_collects_outputs_from_all_modules(self):
        final_status = run_daily_pipeline.build_final_status(
            date_str="2026-06-11",
            trending_status={
                "outputs": {"markdown": "asset/trending_2026-06-11.md"},
                "steps": {"trending": {"success": True}},
                "warnings": [],
                "errors": [],
            },
            social_status={
                "outputs": {"social_cards_dir": "social-card-github-trending-2026-06-11"},
                "steps": {"social_cards": {"success": True}},
                "warnings": ["validator warnings"],
                "errors": [],
            },
            publish_status={
                "outputs": {"publish_copy": "asset/publish_2026-06-11.json"},
                "steps": {"publish_copy": {"success": True}},
                "warnings": [],
                "errors": [],
            },
        )
        self.assertEqual(final_status["date"], "2026-06-11")
        self.assertIn("markdown", final_status["outputs"])
        self.assertIn("social_cards_dir", final_status["outputs"])
        self.assertIn("publish_copy", final_status["outputs"])
        self.assertIn("validator warnings", final_status["warnings"])


if __name__ == "__main__":
    unittest.main()
