# GitHub Trending Automation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a one-command local pipeline that generates the daily GitHub Trending markdown report, cover prompt/image, Xiaohongshu social cards, validation results, publish-copy JSON, and a unified status file while preserving partial outputs on failure.

**Architecture:** Keep `skills/trending.py` as the report-and-cover producer, then add two focused Python modules for social-card generation and publish-copy generation, plus one Python orchestrator that calls all modules and merges status. Use Playwright screenshots and the existing `validate-social-deck.mjs` validator as subprocess-driven integration points rather than reimplementing rendering or validation in Python.

**Tech Stack:** Python 3.11+, `requests`, `bs4`, `openai`, `Pillow`, Node.js, Playwright, existing `validate-social-deck.mjs`, `unittest`

---

## File Structure

**Create**

- `F:\obsidian_agent\agent\git_trending\scripts\__init__.py`
  - Mark `scripts` as an importable package for tests and orchestration.
- `F:\obsidian_agent\agent\git_trending\scripts\build_publish_copy.py`
  - Generate deterministic title/body/tag output and save `asset/publish_YYYY-MM-DD.json`.
- `F:\obsidian_agent\agent\git_trending\scripts\build_social_cards.py`
  - Build the dated social-card directory, capture repo screenshots, generate `index.html`, create `render.cjs`, run rendering, and run validation.
- `F:\obsidian_agent\agent\git_trending\scripts\run_daily_pipeline.py`
  - Orchestrate `skills.trending`, social-card generation, publish-copy generation, and final status merge.
- `F:\obsidian_agent\agent\git_trending\tests\test_build_publish_copy.py`
  - Unit tests for title/body/tag generation and publish JSON shape.
- `F:\obsidian_agent\agent\git_trending\tests\test_build_social_cards.py`
  - Unit tests for top-five extraction, dated-path generation, and validation-status normalization.
- `F:\obsidian_agent\agent\git_trending\tests\test_run_daily_pipeline.py`
  - Unit tests for merged status behavior and partial-failure preservation.

**Modify**

- `F:\obsidian_agent\agent\git_trending\skills\trending.py`
  - Expose reusable helpers for date-based paths and optional main entry invocation from orchestrator without changing current output contract.
- `F:\obsidian_agent\agent\git_trending\tests\test_trending.py`
  - Fix existing encoding-broken assertions and expand lightweight helper coverage if required.

---

### Task 1: Stabilize `skills.trending` as a reusable producer

**Files:**
- Modify: `F:\obsidian_agent\agent\git_trending\skills\trending.py`
- Modify: `F:\obsidian_agent\agent\git_trending\tests\test_trending.py`
- Test: `F:\obsidian_agent\agent\git_trending\tests\test_trending.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from datetime import date

from skills import trending


class TrendingHelperTests(unittest.TestCase):
    def test_output_path_uses_supplied_date(self):
        path = trending.output_path_for(date(2026, 6, 11), "publish", "json")
        self.assertTrue(str(path).endswith("asset\\publish_2026-06-11.json"))

    def test_extract_top_names_limits_count(self):
        repos = [{"name": f"owner/repo-{i}"} for i in range(1, 8)]
        self.assertEqual(
            trending.extract_top_names(repos, count=3),
            ["owner/repo-1", "owner/repo-2", "owner/repo-3"],
        )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_trending.TrendingHelperTests -v`

Expected: FAIL because `output_path_for` does not exist yet, or because helper behavior is not wired for external date input.

- [ ] **Step 3: Write minimal implementation**

```python
def output_path_for(target_date: date, prefix: str, suffix: str) -> Path:
    return ASSET_DIR / f"{prefix}_{target_date.isoformat()}.{suffix}"


def output_path(prefix: str, suffix: str) -> Path:
    return output_path_for(TODAY, prefix, suffix)
```

Also normalize broken static Chinese strings in `test_trending.py` so they assert against valid UTF-8 text:

```python
self.assertEqual(prompt["headline_top"], "本周的")
self.assertEqual(prompt["headline_main"], "GitHub")
self.assertEqual(prompt["subtitle"], "大家在关注什么好东西")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_trending.TrendingHelperTests tests.test_trending.TrendingTests -v`

Expected: PASS for both helper tests and existing trending tests.

- [ ] **Step 5: Commit**

```bash
git add skills/trending.py tests/test_trending.py
git commit -m "refactor: expose reusable trending helpers"
```

---

### Task 2: Add deterministic publish-copy generation

**Files:**
- Create: `F:\obsidian_agent\agent\git_trending\scripts\build_publish_copy.py`
- Create: `F:\obsidian_agent\agent\git_trending\tests\test_build_publish_copy.py`
- Modify: `F:\obsidian_agent\agent\git_trending\skills\trending.py`
- Test: `F:\obsidian_agent\agent\git_trending\tests\test_build_publish_copy.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from datetime import date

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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_build_publish_copy -v`

Expected: FAIL because `scripts.build_publish_copy` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

```python
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from skills.trending import ASSET_DIR, extract_top_names, output_path_for


DEFAULT_TAGS = [
    "#GitHub",
    "#开源项目",
    "#AI工具",
    "#AI代理",
    "#效率工具",
    "#自动化工作流",
    "#内容自动化",
    "#程序员日常",
    "#独立开发者",
    "#产品观察",
    "#技术趋势",
    "#值得收藏",
]


def build_publish_payload(target_date: date, repos: list[dict]) -> dict:
    top_names = extract_top_names(repos, count=5)
    titles = [
        "今天 GitHub 热门，我建议先看这 5 个项目",
        "今天的 GitHub，真正值得点开的 5 个项目",
        "GitHub 今日热榜拆解：这 5 个项目最值得细看",
    ]
    body = (
        "今天把 GitHub Trending 认真过了一遍，发现现在的热门项目已经不只是“谁更会调模型”，"
        "而是在比谁更像能接进真实工作流的工具。\n\n"
        f"我最后筛出 5 个最值得看的方向：\n- {top_names[0]}\n- {top_names[1]}\n- {top_names[2]}\n- {top_names[3]}\n- {top_names[4]}\n\n"
        "我自己的结论是：今天 GitHub 最值得关注的，不是最炫的 demo，而是那些能直接嵌进真实工作流、能复用、能交付的项目。"
    )
    return {
        "date": target_date.isoformat(),
        "titles": titles,
        "recommended_title": titles[0],
        "body": body,
        "tags": DEFAULT_TAGS,
    }


def save_publish_payload(target_date: date, payload: dict) -> Path:
    path = output_path_for(target_date, "publish", "json")
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_build_publish_copy -v`

Expected: PASS, with deterministic payload structure and expected content.

- [ ] **Step 5: Commit**

```bash
git add scripts/__init__.py scripts/build_publish_copy.py tests/test_build_publish_copy.py
git commit -m "feat: add deterministic publish copy generator"
```

---

### Task 3: Add social-card generation primitives and status normalization

**Files:**
- Create: `F:\obsidian_agent\agent\git_trending\scripts\build_social_cards.py`
- Create: `F:\obsidian_agent\agent\git_trending\tests\test_build_social_cards.py`
- Modify: `F:\obsidian_agent\agent\git_trending\package.json` (only if script alias is needed; otherwise no change)
- Test: `F:\obsidian_agent\agent\git_trending\tests\test_build_social_cards.py`

- [ ] **Step 1: Write the failing test**

```python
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
        self.assertEqual([repo["name"] for repo in featured], [f"owner/repo-{i}" for i in range(1, 6)])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_build_social_cards -v`

Expected: FAIL because `build_social_cards` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

```python
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from skills.trending import ROOT_DIR, extract_top_names


def social_card_dir(target_date: date) -> Path:
    return ROOT_DIR / f"social-card-github-trending-{target_date.isoformat()}"


def pick_featured_repos(repos: list[dict]) -> list[dict]:
    top_names = set(extract_top_names(repos, count=5))
    return [repo for repo in repos if repo["name"] in top_names][:5]


def normalize_validation_output(text: str) -> dict:
    fail_match = re.search(r"(\d+)\s+fails", text)
    warn_match = re.search(r"(\d+)\s+warns", text)
    fail_count = int(fail_match.group(1)) if fail_match else 0
    warn_count = int(warn_match.group(1)) if warn_match else 0
    return {
        "raw": text,
        "has_fail": fail_count > 0,
        "fail_count": fail_count,
        "warn_count": warn_count,
    }


def save_validation_payload(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
```

Do not implement real screenshot/render subprocess calls yet in this step; keep this task focused on stable, testable primitives.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_build_social_cards -v`

Expected: PASS for directory naming, featured repo selection, and validation normalization.

- [ ] **Step 5: Commit**

```bash
git add scripts/build_social_cards.py tests/test_build_social_cards.py
git commit -m "feat: add social card pipeline primitives"
```

---

### Task 4: Add orchestrator status-merging behavior

**Files:**
- Create: `F:\obsidian_agent\agent\git_trending\scripts\run_daily_pipeline.py`
- Create: `F:\obsidian_agent\agent\git_trending\tests\test_run_daily_pipeline.py`
- Test: `F:\obsidian_agent\agent\git_trending\tests\test_run_daily_pipeline.py`

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_run_daily_pipeline -v`

Expected: FAIL because `run_daily_pipeline` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

```python
from __future__ import annotations

from copy import deepcopy


def merge_module_status(base: dict, module: dict) -> dict:
    merged = deepcopy(base)
    merged.setdefault("steps", {}).update(module.get("steps", {}))
    merged.setdefault("outputs", {}).update(module.get("outputs", {}))
    merged.setdefault("warnings", []).extend(module.get("warnings", []))
    merged.setdefault("errors", []).extend(module.get("errors", []))
    return merged
```

Add a minimal `main()` shell around this later; keep this first step focused on the merge contract.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_run_daily_pipeline -v`

Expected: PASS with preserved outputs and merged warnings/errors.

- [ ] **Step 5: Commit**

```bash
git add scripts/run_daily_pipeline.py tests/test_run_daily_pipeline.py
git commit -m "feat: add pipeline status merge utility"
```

---

### Task 5: Implement real social-card generation workflow

**Files:**
- Modify: `F:\obsidian_agent\agent\git_trending\scripts\build_social_cards.py`
- Test: `F:\obsidian_agent\agent\git_trending\tests\test_build_social_cards.py`
- Integration target: `F:\obsidian_agent\agent\git_trending\social-card-github-trending-YYYY-MM-DD\`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from datetime import date

from scripts import build_social_cards


class BuildSocialCardsHtmlTests(unittest.TestCase):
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_build_social_cards.BuildSocialCardsHtmlTests -v`

Expected: FAIL because `build_index_html` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

```python
def slugged_repo_image(repo_name: str) -> str:
    return "gh-" + repo_name.split("/")[-1].lower().replace("_", "-") + ".png"


def build_index_html(target_date: date, repos: list[dict]) -> str:
    featured = pick_featured_repos(repos)
    return f"""<!doctype html>
<html lang="zh-CN" data-accent="ikb">
<head><meta charset="utf-8"><title>GitHub Trending 小红书教程 | Swiss Style</title></head>
<body>
  <main class="sheet">
    <section id="xhs-04">{featured[0]["name"]}<img src="assets/{slugged_repo_image(featured[0]["name"])}"></section>
    <section id="xhs-05">{featured[1]["name"]}<img src="assets/{slugged_repo_image(featured[1]["name"])}"></section>
    <section id="xhs-06">{featured[2]["name"]}<img src="assets/{slugged_repo_image(featured[2]["name"])}"></section>
    <section id="xhs-07">{featured[3]["name"]}{featured[4]["name"]}</section>
  </main>
</body>
</html>"""
```

Then extend the same file with:

- `write_render_script(task_dir: Path) -> Path`
- `capture_repo_screenshots(target_date: date, repos: list[dict]) -> dict`
- `render_social_cards(task_dir: Path) -> subprocess.CompletedProcess`
- `run_validator(task_dir: Path) -> dict`
- `build_social_cards(target_date: date, repos: list[dict], markdown_path: Path) -> dict`

Use subprocesses rather than in-process Playwright:

```python
subprocess.run(["node", str(task_dir / "render.cjs")], check=True, cwd=ROOT_DIR)
subprocess.run(
    ["node", str(skill_dir / "validate-social-deck.mjs"), str(task_dir), "--style=swiss"],
    check=False,
    cwd=ROOT_DIR,
    capture_output=True,
    text=True,
)
```

Screenshot capture should reuse the already working repo list and write files into `task_dir / "assets"`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_build_social_cards -v`

Expected: PASS for unit tests.

Then run integration:

Run: `python scripts/build_social_cards.py --date 2026-06-11`

Expected:
- Generates `social-card-github-trending-2026-06-11\index.html`
- Generates `output\xhs-01-cover.png` through `output\xhs-08-summary.png`
- Writes `validation.json`

- [ ] **Step 5: Commit**

```bash
git add scripts/build_social_cards.py tests/test_build_social_cards.py
git commit -m "feat: automate social card generation pipeline"
```

---

### Task 6: Implement real publish-copy CLI and persistence

**Files:**
- Modify: `F:\obsidian_agent\agent\git_trending\scripts\build_publish_copy.py`
- Test: `F:\obsidian_agent\agent\git_trending\tests\test_build_publish_copy.py`

- [ ] **Step 1: Write the failing test**

```python
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from scripts import build_publish_copy


class BuildPublishCopySaveTests(unittest.TestCase):
    def test_save_publish_payload_writes_json_file(self):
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_build_publish_copy.BuildPublishCopySaveTests -v`

Expected: FAIL because `save_payload_to_path` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

```python
def save_payload_to_path(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    target_date = date.fromisoformat(args.date)
    raw_path = output_path_for(target_date, "trending_raw", "json")
    repos = json.loads(raw_path.read_text(encoding="utf-8"))
    payload = build_publish_payload(target_date, repos)
    out_path = output_path_for(target_date, "publish", "json")
    save_payload_to_path(out_path, payload)
    print(json.dumps({"outputs": {"publish_copy": str(out_path)}}, ensure_ascii=False, indent=2))
    return 0
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_build_publish_copy -v`

Expected: PASS.

Then run integration:

Run: `python scripts/build_publish_copy.py --date 2026-06-11`

Expected: creates `asset\publish_2026-06-11.json` and prints a JSON summary.

- [ ] **Step 5: Commit**

```bash
git add scripts/build_publish_copy.py tests/test_build_publish_copy.py
git commit -m "feat: add publish copy cli output"
```

---

### Task 7: Implement end-to-end orchestrator

**Files:**
- Modify: `F:\obsidian_agent\agent\git_trending\scripts\run_daily_pipeline.py`
- Modify: `F:\obsidian_agent\agent\git_trending\scripts\build_social_cards.py`
- Modify: `F:\obsidian_agent\agent\git_trending\scripts\build_publish_copy.py`
- Test: `F:\obsidian_agent\agent\git_trending\tests\test_run_daily_pipeline.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest

from scripts import run_daily_pipeline


class RunDailyPipelineFinalStatusTests(unittest.TestCase):
    def test_build_final_status_collects_outputs_from_all_modules(self):
        final_status = run_daily_pipeline.build_final_status(
            date_str="2026-06-11",
            trending_status={"outputs": {"markdown": "asset/trending_2026-06-11.md"}, "steps": {"trending": {"success": True}}, "warnings": [], "errors": []},
            social_status={"outputs": {"social_cards_dir": "social-card-github-trending-2026-06-11"}, "steps": {"social_cards": {"success": True}}, "warnings": ["validator warnings"], "errors": []},
            publish_status={"outputs": {"publish_copy": "asset/publish_2026-06-11.json"}, "steps": {"publish_copy": {"success": True}}, "warnings": [], "errors": []},
        )
        self.assertEqual(final_status["date"], "2026-06-11")
        self.assertIn("markdown", final_status["outputs"])
        self.assertIn("social_cards_dir", final_status["outputs"])
        self.assertIn("publish_copy", final_status["outputs"])
        self.assertIn("validator warnings", final_status["warnings"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_run_daily_pipeline.RunDailyPipelineFinalStatusTests -v`

Expected: FAIL because `build_final_status` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

```python
import argparse
import json
import subprocess
from datetime import date

from skills import trending
from scripts import build_publish_copy, build_social_cards


def build_final_status(date_str: str, trending_status: dict, social_status: dict, publish_status: dict) -> dict:
    status = {"date": date_str, "steps": {}, "outputs": {}, "warnings": [], "errors": []}
    status = merge_module_status(status, trending_status)
    status = merge_module_status(status, social_status)
    status = merge_module_status(status, publish_status)
    return status


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    target_date = date.fromisoformat(args.date)

    trending_exit = trending.main()
    trending_status = json.loads(trending.output_path_for(target_date, "run_status", "json").read_text(encoding="utf-8"))

    raw_repos = json.loads(trending.output_path_for(target_date, "trending_raw", "json").read_text(encoding="utf-8"))
    markdown_path = trending.output_path_for(target_date, "trending", "md")

    social_status = build_social_cards.build_social_cards(target_date, raw_repos, markdown_path)
    publish_payload = build_publish_copy.build_publish_payload(target_date, raw_repos)
    publish_path = build_publish_copy.save_publish_payload(target_date, publish_payload)
    publish_status = {
        "steps": {"publish_copy": {"success": True}},
        "outputs": {"publish_copy": str(publish_path)},
        "warnings": [],
        "errors": [],
    }

    final_status = build_final_status(target_date.isoformat(), trending_status, social_status, publish_status)
    status_path = trending.output_path_for(target_date, "run_status", "json")
    status_path.write_text(json.dumps(final_status, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(final_status, ensure_ascii=False, indent=2))
    return 0 if not final_status["errors"] else 1
```

If `trending.main()` cannot safely be reused due to current date globals, change `skills.trending` first so the orchestrator can call a parameterized `run(target_date: date) -> dict`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_run_daily_pipeline -v`

Expected: PASS for merge and final-status tests.

Then run integration:

Run: `python scripts/run_daily_pipeline.py --date 2026-06-11`

Expected:
- Regenerates markdown, cover prompt, cover image
- Regenerates social-card outputs and validation JSON
- Generates publish JSON
- Rewrites unified `asset\run_status_2026-06-11.json`

- [ ] **Step 5: Commit**

```bash
git add scripts/run_daily_pipeline.py scripts/build_social_cards.py scripts/build_publish_copy.py tests/test_run_daily_pipeline.py
git commit -m "feat: add end-to-end daily pipeline orchestrator"
```

---

### Task 8: Final verification and docs touch-up

**Files:**
- Modify: `F:\obsidian_agent\agent\git_trending\docs\superpowers\specs\2026-06-11-github-trending-automation-design.md` (only if implementation requires note updates)
- Verify: `F:\obsidian_agent\agent\git_trending\asset\run_status_2026-06-11.json`

- [ ] **Step 1: Run full targeted test suite**

Run: `python -m unittest tests.test_trending tests.test_build_publish_copy tests.test_build_social_cards tests.test_run_daily_pipeline -v`

Expected: PASS for all unit tests.

- [ ] **Step 2: Run full pipeline integration**

Run: `python scripts/run_daily_pipeline.py --date 2026-06-11`

Expected:
- stdout prints final JSON status
- `asset\trending_2026-06-11.md` exists
- `asset\cover_prompt_2026-06-11.json` exists
- `asset\cover_2026-06-11.png` exists
- `asset\publish_2026-06-11.json` exists
- `social-card-github-trending-2026-06-11\output\*.png` exists
- `asset\run_status_2026-06-11.json` exists

- [ ] **Step 3: Verify validator result**

Run: `node C:\Users\lenovo\.claude\skills\guizang-social-card-skill\validate-social-deck.mjs F:\obsidian_agent\agent\git_trending\social-card-github-trending-2026-06-11 --style=swiss`

Expected: `0 fails`; warnings allowed and must be reflected in status output.

- [ ] **Step 4: Update docs only if actual implementation diverged**

```markdown
If any function names, output keys, or file boundaries changed during implementation, update the design spec inline so it matches the code.
```

- [ ] **Step 5: Commit**

```bash
git add docs/superpowers/specs/2026-06-11-github-trending-automation-design.md asset/run_status_2026-06-11.json
git commit -m "chore: verify github trending automation pipeline"
```

---

## Self-Review

### Spec coverage

- Unified one-command pipeline: covered by Task 7.
- Social-card automation and screenshot capture: covered by Task 5.
- Publish-copy automation: covered by Task 2 and Task 6.
- Partial-output preservation and merged status: covered by Task 4 and Task 7.
- Validation integration: covered by Task 5 and Task 8.
- Existing `skills/trending.py` reuse: covered by Task 1 and Task 7.

No spec requirement is currently unmatched.

### Placeholder scan

- No `TODO`, `TBD`, or “implement later” placeholders remain.
- Commands include exact `python -m unittest` / `python scripts/...` / `node ...` invocations.
- Code steps include concrete function signatures and expected file paths.

### Type consistency

- `build_publish_payload(target_date: date, repos: list[dict]) -> dict` is used consistently.
- `build_social_cards(target_date: date, repos: list[dict], markdown_path: Path) -> dict` is used consistently.
- `merge_module_status(base: dict, module: dict) -> dict` and `build_final_status(...) -> dict` are consistent between tasks.

