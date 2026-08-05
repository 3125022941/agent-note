"""Convert a boss export JSON envelope from stdin into a privacy-minimized HTML report."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any


PUBLIC_FIELDS = ("title", "company", "salary", "city", "experience", "education", "skills")


def public_jobs(envelope: dict[str, Any]) -> list[dict[str, Any]]:
    if not envelope.get("ok"):
        error = envelope.get("error") or {}
        raise ValueError(error.get("message") or "BOSS export failed")
    jobs = (envelope.get("data") or {}).get("jobs")
    if not isinstance(jobs, list):
        raise ValueError("BOSS export returned no jobs")
    return [{field: job.get(field, "") for field in PUBLIC_FIELDS} for job in jobs if isinstance(job, dict)]


def _render_value(value: Any) -> str:
    if isinstance(value, list):
        return " ".join(f'<span class="tag">{html.escape(str(item))}</span>' for item in value)
    return html.escape(str(value))


def render_html(jobs: list[dict[str, Any]]) -> str:
    rows = []
    for index, job in enumerate(jobs, start=1):
        rows.append(
            "<tr>"
            f"<td>{index}</td>"
            f"<td class=\"title\">{_render_value(job['title'])}</td>"
            f"<td class=\"company\">{_render_value(job['company'])}</td>"
            f"<td>{_render_value(job['salary'])}</td>"
            f"<td>{_render_value(job['city'])}</td>"
            f"<td>{_render_value(job['experience'])}</td>"
            f"<td>{_render_value(job['education'])}</td>"
            f"<td>{_render_value(job['skills'])}</td>"
            "</tr>"
        )
    return f"""<!doctype html>
<html lang=\"zh-CN\">
<head>
  <meta charset=\"utf-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <title>上海 Agent 岗位搜索结果</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, \"PingFang SC\", sans-serif; color: #1f2937; margin: 32px auto; max-width: 1200px; padding: 0 20px; }}
    h1 {{ font-size: 24px; margin-bottom: 4px; }}
    p {{ color: #6b7280; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
    th, td {{ border-bottom: 1px solid #e5e7eb; padding: 10px 8px; text-align: left; vertical-align: top; }}
    th {{ background: #f3f4f6; white-space: nowrap; }}
    .title {{ font-weight: 600; }}
    .company {{ color: #047857; }}
    .tag {{ background: #e0f2fe; border-radius: 4px; display: inline-block; font-size: 12px; margin: 1px; padding: 2px 5px; }}
  </style>
</head>
<body>
  <h1>上海 Agent 岗位搜索结果</h1>
  <p>共 {len(jobs)} 条；包含薪资，不包含福利、招聘者和平台职位标识。</p>
  <table>
    <thead><tr><th>#</th><th>岗位</th><th>公司</th><th>薪资</th><th>城市</th><th>经验</th><th>学历</th><th>技能</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert boss export JSON into salary-inclusive HTML")
    parser.add_argument("--output", required=True, help="HTML output path")
    args = parser.parse_args()
    try:
        envelope = json.load(sys.stdin)
        output = Path(args.output)
        output.write_text(render_html(public_jobs(envelope)), encoding="utf-8")
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"export conversion failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
