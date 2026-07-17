from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from skills.trending import extract_top_names, output_path_for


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
        "我最后筛出 5 个最值得看的方向：\n"
        f"1. {top_names[0]}\n"
        f"2. {top_names[1]}\n"
        f"3. {top_names[2]}\n"
        f"4. {top_names[3]}\n"
        f"5. {top_names[4]}\n\n"
        "我自己的结论是：今天 GitHub 最值得关注的，不是最炫的 demo，而是那些能直接嵌进真实工作流、能复用、能交付的项目。"
    )
    return {
        "date": target_date.isoformat(),
        "titles": titles,
        "recommended_title": titles[0],
        "body": body,
        "tags": DEFAULT_TAGS,
    }


def save_payload_to_path(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def save_publish_payload(target_date: date, payload: dict) -> Path:
    return save_payload_to_path(output_path_for(target_date, "publish", "json"), payload)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    target_date = date.fromisoformat(args.date)
    raw_path = output_path_for(target_date, "trending_raw", "json")
    repos = json.loads(raw_path.read_text(encoding="utf-8"))
    payload = build_publish_payload(target_date, repos)
    out_path = save_publish_payload(target_date, payload)
    print(json.dumps({"outputs": {"publish_copy": str(out_path)}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
