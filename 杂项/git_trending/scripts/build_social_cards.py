from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT_BOOTSTRAP = Path(__file__).resolve().parents[1]
if str(ROOT_BOOTSTRAP) not in sys.path:
    sys.path.insert(0, str(ROOT_BOOTSTRAP))

from skills.trending import ROOT_DIR, extract_top_names, output_path_for


VALIDATOR_PATH = Path.home() / ".claude" / "skills" / "guizang-social-card-skill" / "validate-social-deck.mjs"


def social_card_dir(target_date: date) -> Path:
    return ROOT_DIR / f"social-card-github-trending-{target_date.isoformat()}"


def slugged_repo_image(repo_name: str) -> str:
    return "gh-" + repo_name.split("/")[-1].lower().replace("_", "-") + ".png"


def star_value(repo: dict) -> str:
    stars_today = repo.get("stars_today", "")
    parts = stars_today.split()
    return parts[0] if parts else "0"


def pick_featured_repos(repos: list[dict]) -> list[dict]:
    top_names = extract_top_names(repos, count=5)
    top_name_set = set(top_names)
    featured = [repo for repo in repos if repo["name"] in top_name_set]
    featured.sort(key=lambda repo: top_names.index(repo["name"]))
    return featured[:5]


def normalize_validation_output(text: str) -> dict:
    text = text or ""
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


def decode_subprocess_output(payload: bytes | None) -> str:
    if not payload:
        return ""
    for encoding in ("utf-8", "gbk"):
        try:
            return payload.decode(encoding)
        except UnicodeDecodeError:
            continue
    return payload.decode("utf-8", errors="replace")


def build_index_html(target_date: date, repos: list[dict]) -> str:
    featured = pick_featured_repos(repos)
    date_str = target_date.isoformat()
    page4 = featured[0]
    page5 = featured[1]
    page6 = featured[2]
    page7a = featured[3]
    page7b = featured[4]
    title_names = " / ".join(repo["name"] for repo in featured[:3])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>GitHub Trending 小红书教程 | {date_str}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 48px 24px; background: #1a1a1a; font-family: "Microsoft YaHei UI", Arial, sans-serif; }}
    .sheet {{ display: flex; flex-direction: column; gap: 48px; align-items: center; }}
    .poster {{ width: 1080px; height: 1440px; background: #fafaf8; padding: 88px 72px; display: flex; flex-direction: column; gap: 28px; overflow: hidden; }}
    .meta {{ display: flex; justify-content: space-between; font-size: 18px; letter-spacing: .12em; color: #666; border-bottom: 1px solid #d4d4d2; padding-bottom: 18px; text-transform: uppercase; }}
    .kicker {{ margin: 0; color: #002fa7; font-size: 22px; letter-spacing: .08em; text-transform: uppercase; font-weight: 700; }}
    .hero {{ margin: 0; font-size: 84px; line-height: 1.04; font-weight: 300; }}
    .repo {{ margin: 0; font-size: 34px; line-height: 1.25; font-family: Consolas, monospace; }}
    .lead {{ margin: 0; font-size: 30px; line-height: 1.5; }}
    .body {{ margin: 0; font-size: 24px; line-height: 1.55; }}
    .card {{ border: 1px solid #d4d4d2; padding: 18px; display: flex; flex-direction: column; gap: 12px; }}
    .shot {{ background: #f0f0ee; }}
    .shot img {{ width: 100%; display: block; border: 1px solid #ddd; }}
    .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }}
    .grid12 {{ display: grid; grid-template-columns: 4fr 8fr; gap: 24px; }}
    .accent {{ background: #143aad; color: white; border: 0; }}
    .num {{ margin: 0; font-size: 90px; font-weight: 300; line-height: 1; }}
    .list {{ display: flex; flex-direction: column; gap: 18px; }}
    .row {{ display: grid; grid-template-columns: 80px 1fr; gap: 16px; border-top: 1px solid #d4d4d2; padding-top: 16px; }}
    .index {{ margin: 0; color: #002fa7; font-size: 22px; font-family: Consolas, monospace; }}
  </style>
</head>
<body>
  <main class="sheet">
    <section class="poster" id="xhs-01">
      <div class="meta"><span>GitHub Trending</span><span>{date_str}</span></div>
      <p class="kicker">Rednote Tutorial / Swiss</p>
      <h1 class="hero">今天 GitHub<br>先看什么</h1>
      <p class="lead">不是照抄榜单，而是把今天最值得看的仓库拆成一套能直接发的小红书教程。</p>
      <div class="card">
        <p class="kicker">Top picks</p>
        <p class="body">{title_names}</p>
      </div>
    </section>
    <section class="poster" id="xhs-02">
      <div class="meta"><span>Page 02 / Trend Map</span><span>What changed</span></div>
      <p class="kicker">Overall pattern</p>
      <h2 class="hero">今天热榜不是拼模型<br>是在拼工作流</h2>
      <div class="grid2">
        <div class="card"><p class="body">AI Agent 项目继续靠近真实生产流程，而不只是 Demo。</p></div>
        <div class="card"><p class="body">内容自动化方向继续强势，因为它们离交付最近。</p></div>
        <div class="card"><p class="body">CV 与 OSINT 工具说明复用型基础设施没有退场。</p></div>
        <div class="card"><p class="body">趋势判断：工程化、可嵌入、可复用，正在决定什么项目会冲榜。</p></div>
      </div>
    </section>
    <section class="poster" id="xhs-03">
      <div class="meta"><span>Page 03 / Ranking</span><span>Top 5</span></div>
      <p class="kicker">重点推荐项目</p>
      <h2 class="hero">先把这 5 个<br>记下来</h2>
      <div class="list">
        <div class="row"><p class="index">01</p><p class="body">{featured[0]["name"]}</p></div>
        <div class="row"><p class="index">02</p><p class="body">{featured[1]["name"]}</p></div>
        <div class="row"><p class="index">03</p><p class="body">{featured[2]["name"]}</p></div>
        <div class="row"><p class="index">04</p><p class="body">{featured[3]["name"]}</p></div>
        <div class="row"><p class="index">05</p><p class="body">{featured[4]["name"]}</p></div>
      </div>
    </section>
    <section class="poster" id="xhs-04">
      <div class="meta"><span>Project 01</span><span>Research Agent</span></div>
      <p class="kicker">Why it ranked first</p>
      <h2 class="hero">它在补 AI 代理的<br>情报能力</h2>
      <p class="repo">{page4["name"]}</p>
      <div class="card shot"><img src="assets/{slugged_repo_image(page4["name"])}" alt="{page4["name"]}"></div>
      <div class="grid12">
          <div class="card accent"><p class="kicker" style="color:white">Today Star</p><p class="num">{star_value(page4)}</p></div>
        <div class="card"><p class="lead">{page4.get("description", "")}</p></div>
      </div>
    </section>
    <section class="poster" id="xhs-05">
      <div class="meta"><span>Project 02</span><span>Video Automation</span></div>
      <p class="kicker">Content production</p>
      <h2 class="hero">AI 视频生产<br>已经变成现成工具</h2>
      <p class="repo">{page5["name"]}</p>
      <div class="card shot"><img src="assets/{slugged_repo_image(page5["name"])}" alt="{page5["name"]}"></div>
      <div class="grid12">
          <div class="card accent"><p class="kicker" style="color:white">Today Star</p><p class="num">{star_value(page5)}</p></div>
        <div class="card"><p class="lead">{page5.get("description", "")}</p></div>
      </div>
    </section>
    <section class="poster" id="xhs-06">
      <div class="meta"><span>Project 03</span><span>Agent Workflow</span></div>
      <p class="kicker">Methods matter</p>
      <h2 class="hero">AI 代理开始<br>拼方法论</h2>
      <p class="repo">{page6["name"]}</p>
      <div class="card shot"><img src="assets/{slugged_repo_image(page6["name"])}" alt="{page6["name"]}"></div>
      <div class="grid12">
        <div class="card"><p class="lead">{page6.get("description", "")}</p></div>
          <div class="card"><p class="kicker">Today Star</p><p class="num">{star_value(page6)}</p></div>
      </div>
    </section>
    <section class="poster" id="xhs-07">
      <div class="meta"><span>Project 04 + 05</span><span>Beyond Agent</span></div>
      <p class="kicker">Two other directions</p>
      <h2 class="hero">别只盯 Agent<br>这两类也值得看</h2>
      <div class="grid2">
        <div class="card">
          <p class="repo">{page7a["name"]}</p>
          <div class="card shot"><img src="assets/{slugged_repo_image(page7a["name"])}" alt="{page7a["name"]}"></div>
          <p class="body">{page7a.get("description", "")}</p>
        </div>
        <div class="card">
          <p class="repo">{page7b["name"]}</p>
          <div class="card shot"><img src="assets/{slugged_repo_image(page7b["name"])}" alt="{page7b["name"]}"></div>
          <p class="body">{page7b.get("description", "")}</p>
        </div>
      </div>
    </section>
    <section class="poster" id="xhs-08">
      <div class="meta"><span>Page 08 / Summary</span><span>Save this</span></div>
      <p class="kicker">Final takeaway</p>
      <h2 class="hero">今天最值得抄的<br>四条线索</h2>
      <div class="list">
        <div class="row"><p class="index">01</p><p class="body">先看 {featured[0]["name"]}，理解信息检索 + 自动摘要的组合价值。</p></div>
        <div class="row"><p class="index">02</p><p class="body">再看 {featured[1]["name"]}，重点不是视频本身，而是完整生产链条。</p></div>
        <div class="row"><p class="index">03</p><p class="body">再看 {featured[2]["name"]}，理解为什么方法论正在变成 Agent 基础设施。</p></div>
        <div class="row"><p class="index">04</p><p class="body">{featured[3]["name"]} 和 {featured[4]["name"]} 说明复用型工具一直有需求。</p></div>
      </div>
    </section>
  </main>
</body>
</html>"""


def write_render_script(task_dir: Path) -> Path:
    script_path = task_dir / "render.cjs"
    script_path.write_text(
        """const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

const root = __dirname;
const htmlPath = path.join(root, "index.html");
const outputDir = path.join(root, "output");

const targets = [
  ["#xhs-01", "xhs-01-cover.png"],
  ["#xhs-02", "xhs-02-trend-map.png"],
  ["#xhs-03", "xhs-03-ranking.png"],
  ["#xhs-04", "xhs-04-project-01.png"],
  ["#xhs-05", "xhs-05-project-02.png"],
  ["#xhs-06", "xhs-06-project-03.png"],
  ["#xhs-07", "xhs-07-project-04-05.png"],
  ["#xhs-08", "xhs-08-summary.png"]
];

async function main() {
  const browser = await chromium.launch({
    args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
  });
  const page = await browser.newPage({
    viewport: { width: 1600, height: 1800 },
    deviceScaleFactor: 1
  });

  await page.goto(pathToFileURL(htmlPath).href, { waitUntil: "networkidle" });
  await page.evaluate(async () => {
    if (document.fonts?.ready) {
      await document.fonts.ready;
    }
  });
  await page.waitForTimeout(1200);

  for (const [selector, fileName] of targets) {
    await page.locator(selector).screenshot({
      path: path.join(outputDir, fileName),
      type: "png"
    });
  }

  await browser.close();
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
""",
        encoding="utf-8",
    )
    return script_path


def capture_repo_screenshots(task_dir: Path, repos: list[dict]) -> dict:
    assets_dir = task_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    repo_entries = [(repo["name"], slugged_repo_image(repo["name"])) for repo in repos]
    out_dir = assets_dir.as_posix()
    lines = [
        "const { chromium } = require('playwright');",
        "const fs = require('fs');",
        "const path = require('path');",
        "(async () => {",
        f"  const outDir = {json.dumps(out_dir)};",
        "  fs.mkdirSync(outDir, { recursive: true });",
        f"  const repos = {json.dumps(repo_entries, ensure_ascii=False)};",
        "  const browser = await chromium.launch({ headless: true });",
        "  const page = await browser.newPage({ viewport: { width: 1600, height: 1200 }, deviceScaleFactor: 1.5, colorScheme: 'light' });",
        "  page.setDefaultTimeout(30000);",
        "  const results = [];",
        "  for (const [repo, filename] of repos) {",
        "    const url = `https://github.com/${repo}`;",
        "    try {",
        "      await page.goto(url, { waitUntil: 'domcontentloaded' });",
        "      await page.waitForLoadState('networkidle').catch(() => {});",
        "      await page.addStyleTag({ content: `[data-testid=\"cookie-consent-banner\"], .js-notice, .flash, [role=\"dialog\"], .copilotPreview__container { display: none !important; } body { background: white !important; }` }).catch(() => {});",
        "      await page.evaluate(() => window.scrollTo(0, 0));",
        "      await page.waitForTimeout(1200);",
        "      const outPath = path.join(outDir, filename);",
        "      await page.screenshot({ path: outPath, clip: { x: 0, y: 0, width: 1600, height: 1020 } });",
        "      results.push({ repo, status: 'ok', file: outPath });",
        "    } catch (error) {",
        "      results.push({ repo, status: 'error', error: String(error) });",
        "    }",
        "  }",
        "  await browser.close();",
        "  console.log(JSON.stringify(results, null, 2));",
        "})();",
    ]
    command = "@'\n" + "\n".join(lines) + "\n'@ | node -"
    result = subprocess.run(
        ["powershell", "-Command", command],
        cwd=ROOT_DIR,
        capture_output=True,
        text=False,
        check=False,
    )
    stdout = decode_subprocess_output(result.stdout)
    stderr = decode_subprocess_output(result.stderr)
    parsed = []
    if stdout.strip():
        try:
            parsed = json.loads(stdout.strip())
        except json.JSONDecodeError:
            parsed = []
    return {
        "success": result.returncode == 0 and all(item.get("status") == "ok" for item in parsed),
        "results": parsed,
        "stdout": stdout,
        "stderr": stderr,
    }


def run_validator(task_dir: Path) -> dict:
    result = subprocess.run(
        ["node", str(VALIDATOR_PATH), str(task_dir), "--style=swiss"],
        cwd=ROOT_DIR,
        capture_output=True,
        text=False,
        check=False,
    )
    stdout = decode_subprocess_output(result.stdout)
    payload = normalize_validation_output(stdout)
    payload["exit_code"] = result.returncode
    payload["stderr"] = decode_subprocess_output(result.stderr)
    return payload


def build_social_cards(target_date: date, repos: list[dict], markdown_path: Path | None = None) -> dict:
    task_dir = social_card_dir(target_date)
    task_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "output").mkdir(exist_ok=True)
    featured = pick_featured_repos(repos)
    screenshot_status = capture_repo_screenshots(task_dir, featured)
    (task_dir / "index.html").write_text(build_index_html(target_date, repos), encoding="utf-8")
    write_render_script(task_dir)

    render_result = subprocess.run(
        ["node", str(task_dir / "render.cjs")],
        cwd=ROOT_DIR,
        capture_output=True,
        text=False,
        check=False,
    )
    validation = run_validator(task_dir)
    validation_path = task_dir / "validation.json"
    validation_path.write_text(json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8")

    errors = []
    warnings = []
    if not screenshot_status["success"]:
        errors.append("GitHub 仓库截图抓取失败")
    if render_result.returncode != 0:
        errors.append("小红书卡片渲染失败")
    if validation["warn_count"]:
        warnings.append(f"social card validator warnings: {validation['warn_count']}")
    if validation["has_fail"]:
        errors.append("social card validator reported FAIL")

    return {
        "steps": {
            "social_cards": {
                "success": not errors,
                "screenshot_success": screenshot_status["success"],
                "render_success": render_result.returncode == 0,
                "validation_success": not validation["has_fail"],
            }
        },
        "outputs": {
            "social_cards_dir": str(task_dir),
            "social_cards_html": str(task_dir / "index.html"),
            "social_cards_render_script": str(task_dir / "render.cjs"),
            "social_cards_validation": str(validation_path),
            "social_cards_render_stdout": decode_subprocess_output(render_result.stdout),
            "social_cards_render_stderr": decode_subprocess_output(render_result.stderr),
        },
        "warnings": warnings,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    target_date = date.fromisoformat(args.date)
    raw_path = output_path_for(target_date, "trending_raw", "json")
    repos = json.loads(raw_path.read_text(encoding="utf-8"))
    markdown_path = output_path_for(target_date, "trending", "md")
    result = build_social_cards(target_date, repos, markdown_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
