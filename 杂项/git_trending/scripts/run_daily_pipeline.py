from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts import build_publish_copy, build_social_cards
from skills import trending

def merge_module_status(base: dict, module: dict) -> dict:
    merged = deepcopy(base)
    merged.setdefault("steps", {}).update(module.get("steps", {}))
    merged.setdefault("outputs", {}).update(module.get("outputs", {}))
    merged.setdefault("warnings", []).extend(module.get("warnings", []))
    merged.setdefault("errors", []).extend(module.get("errors", []))
    return merged


def build_final_status(date_str: str, trending_status: dict, social_status: dict, publish_status: dict) -> dict:
    status = {"date": date_str, "steps": {}, "outputs": {}, "warnings": [], "errors": []}
    status = merge_module_status(status, trending_status)
    status = merge_module_status(status, social_status)
    status = merge_module_status(status, publish_status)
    return status


def empty_status() -> dict:
    return {"steps": {}, "outputs": {}, "warnings": [], "errors": []}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    target_date = date.fromisoformat(args.date)
    status_path = trending.output_path_for(target_date, "run_status", "json")

    trending_status = empty_status()
    try:
        trending.run(target_date)
        if status_path.exists():
            trending_status = merge_module_status(
                trending_status,
                json.loads(status_path.read_text(encoding="utf-8")),
            )
    except Exception as exc:
        reason = f"趋势抓取阶段异常：{exc}"
        trending_status["steps"]["trending_pipeline"] = {"success": False, "reason": reason}
        trending_status["errors"].append(reason)

    raw_path = trending.output_path_for(target_date, "trending_raw", "json")
    markdown_path = trending.output_path_for(target_date, "trending", "md")

    repos: list[dict] = []
    if raw_path.exists():
        try:
            repos = json.loads(raw_path.read_text(encoding="utf-8"))
        except Exception as exc:
            reason = f"读取原始项目列表失败：{exc}"
            trending_status["errors"].append(reason)

    social_status = empty_status()
    if repos:
        try:
            social_status = build_social_cards.build_social_cards(target_date, repos, markdown_path)
        except Exception as exc:
            reason = f"小红书卡片生成异常：{exc}"
            social_status["steps"]["social_cards"] = {"success": False, "reason": reason}
            social_status["errors"].append(reason)
    else:
        social_status["steps"]["social_cards"] = {"success": False, "reason": "缺少原始项目列表"}
        social_status["errors"].append("小红书卡片生成跳过：缺少原始项目列表")

    publish_status = empty_status()
    if repos:
        try:
            publish_payload = build_publish_copy.build_publish_payload(target_date, repos)
            publish_path = build_publish_copy.save_publish_payload(target_date, publish_payload)
            publish_status["steps"]["publish_copy"] = {"success": True}
            publish_status["outputs"]["publish_copy"] = str(publish_path)
        except Exception as exc:
            reason = f"发布文案生成异常：{exc}"
            publish_status["steps"]["publish_copy"] = {"success": False, "reason": reason}
            publish_status["errors"].append(reason)
    else:
        publish_status["steps"]["publish_copy"] = {"success": False, "reason": "缺少原始项目列表"}
        publish_status["errors"].append("发布文案生成跳过：缺少原始项目列表")

    final_status = build_final_status(target_date.isoformat(), trending_status, social_status, publish_status)
    final_status["outputs"]["run_status"] = str(status_path)
    status_path.parent.mkdir(parents=True, exist_ok=True)
    status_path.write_text(json.dumps(final_status, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(final_status, ensure_ascii=False, indent=2))
    return 0 if not final_status["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
