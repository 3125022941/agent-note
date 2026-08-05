import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("export_salary_html.py")


class ExportSalaryHtmlTests(unittest.TestCase):
    def test_creates_html_with_salary_and_without_welfare_or_private_fields(self):
        envelope = {
            "ok": True,
            "data": {
                "jobs": [
                    {
                        "title": "Agent 开发工程师",
                        "company": "示例科技",
                        "salary": "15-30K",
                        "city": "上海",
                        "experience": "1-3年",
                        "education": "本科",
                        "skills": ["Python", "LLM"],
                        "welfare": ["五险一金"],
                        "boss_name": "不应导出",
                        "job_id": "private-job-id",
                    }
                ]
            },
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "report.html"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--output", str(output)],
                input=json.dumps(envelope, ensure_ascii=False),
                text=True,
                encoding="utf-8",
                capture_output=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            html = output.read_text(encoding="utf-8")
            self.assertIn("15-30K", html)
            self.assertIn("薪资", html)
            self.assertNotIn("<th>福利</th>", html)
            self.assertNotIn("五险一金", html)
            self.assertNotIn("不应导出", html)
            self.assertNotIn("private-job-id", html)


if __name__ == "__main__":
    unittest.main()
