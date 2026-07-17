import unittest
from datetime import date

from skills import trending


SAMPLE_HTML = """
<article class="Box-row">
  <h2><a href="/owner/repo"> owner / repo </a></h2>
  <p>Example description for test parsing.</p>
  <span itemprop="programmingLanguage">Python</span>
  <a class="Link--muted">1,234</a>
  <a class="Link--muted">56</a>
  <span class="d-inline-block float-sm-right">789 stars today</span>
</article>
"""


class TrendingTests(unittest.TestCase):
    def test_output_path_uses_supplied_date(self):
        path = trending.output_path_for(date(2026, 6, 11), "publish", "json")
        self.assertTrue(str(path).endswith("asset\\publish_2026-06-11.json"))

    def test_extract_top_names_limits_count(self):
        repos = [{"name": f"owner/repo-{i}"} for i in range(1, 8)]
        self.assertEqual(
            trending.extract_top_names(repos, count=3),
            ["owner/repo-1", "owner/repo-2", "owner/repo-3"],
        )

    def test_parse_repos_extracts_core_fields(self):
        repos = trending.parse_repos(SAMPLE_HTML)
        self.assertEqual(len(repos), 1)
        repo = repos[0]
        self.assertEqual(repo["name"], "owner/repo")
        self.assertEqual(repo["language"], "Python")
        self.assertEqual(repo["stars_today"], "789 stars today")
        self.assertIn("Example description", repo["description"])

    def test_build_cover_prompt_uses_top_five_names(self):
        repos = [{"name": f"owner/repo-{i}"} for i in range(1, 7)]
        prompt = trending.build_cover_prompt(repos)
        self.assertEqual(len(prompt["top_repos"]), 5)
        self.assertEqual(prompt["top_repos"][0], "owner/repo-1")
        self.assertIn("owner/repo-5", prompt["prompt"])

    def test_short_display_name_prefers_repo_slug(self):
        shortened = trending.short_display_name("owner/repository-name-that-is-way-too-long")
        self.assertFalse(shortened.startswith("owner/"))
        self.assertLessEqual(len(shortened), 18)

    def test_build_cover_prompt_matches_reference_copy(self):
        repos = [{"name": f"owner/repo-{i}"} for i in range(1, 6)]
        prompt = trending.build_cover_prompt(repos)
        self.assertEqual(prompt["headline_top"], "本周的")
        self.assertEqual(prompt["headline_main"], "GitHub")
        self.assertEqual(prompt["subtitle"], "大家在关注什么好东西")
        self.assertTrue(prompt["avatar_reference_path"].endswith(".png"))

    def test_extract_featured_names_prefers_summary_top_five(self):
        summary = """
## 重点推荐项目（Top 5）
### 1. **team/alpha** ⭐ 123 stars today
说明
### 2. **team/beta** ⭐ 120 stars today
说明
### 3. **team/gamma** ⭐ 119 stars today
说明
### 4. **team/delta** ⭐ 118 stars today
说明
### 5. **team/epsilon** ⭐ 117 stars today
说明
### 6. **team/zeta** ⭐ 116 stars today
说明
"""
        featured = trending.extract_featured_names_from_summary(summary)
        self.assertEqual(
            featured,
            ["team/alpha", "team/beta", "team/gamma", "team/delta", "team/epsilon"],
        )


if __name__ == "__main__":
    unittest.main()
