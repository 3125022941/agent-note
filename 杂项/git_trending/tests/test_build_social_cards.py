import unittest
from datetime import date

from scripts import build_social_cards


class BuildSocialCardsTests(unittest.TestCase):
    def test_social_card_dir_uses_date(self):
        path = build_social_cards.social_card_dir(date(2026, 6, 11))
        self.assertTrue(str(path).endswith("social-card-github-trending-2026-06-11"))

    def test_normalize_validation_output_marks_warn_without_failure(self):
        output = (
            "sections: 8  ·  0 clean  ·  0 fails  ·  8 warns\n"
            "rules:    R5=8\n"
        )
        payload = build_social_cards.normalize_validation_output(output)
        self.assertFalse(payload["has_fail"])
        self.assertEqual(payload["warn_count"], 8)

    def test_pick_featured_repos_prefers_first_five(self):
        repos = [{"name": f"owner/repo-{i}"} for i in range(1, 7)]
        featured = build_social_cards.pick_featured_repos(repos)
        self.assertEqual(
            [repo["name"] for repo in featured],
            [f"owner/repo-{i}" for i in range(1, 6)],
        )

    def test_build_index_html_includes_featured_repo_names_and_images(self):
        repos = [
            {"name": "mvanhorn/last30days-skill"},
            {"name": "harry0703/MoneyPrinterTurbo"},
            {"name": "obra/superpowers"},
            {"name": "roboflow/supervision"},
            {"name": "soxoj/maigret"},
        ]

        html = build_social_cards.build_index_html(date(2026, 6, 11), repos)

        self.assertIn("mvanhorn/last30days-skill", html)
        self.assertIn("assets/gh-last30days-skill.png", html)
        self.assertIn("soxoj/maigret", html)


if __name__ == "__main__":
    unittest.main()
