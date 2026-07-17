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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    target_date = date.fromisoformat(args.date)

    trending.run(target_date)
    status_path = trending.output_path_for(target_date, "run_status", "json")
    trending_status = json.loads(status_path.read_text(encoding="utf-8"))

    raw_path = trending.output_path_for(target_date, "trending_raw", "json")
    repos = json.loads(raw_path.read_text(encoding="utf-8"))
    markdown_path = trending.output_path_for(target_date, "trending", "md")

    social_status = build_social_cards.build_social_cards(target_date, repos, markdown_path)
    publish_payload = build_publish_copy.build_publish_payload(target_date, repos)
    publish_path = build_publish_copy.save_publish_payload(target_date, publish_payload)
    publish_status = {
        "steps": {"publish_copy": {"success": True}},
        "outputs": {"publish_copy": str(publish_path)},
        "warnings": [],
        "errors": [],
    }

    final_status = build_final_status(target_date.isoformat(), trending_status, social_status, publish_status)
    status_path.write_text(json.dumps(final_status, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(final_status, ensure_ascii=False, indent=2))
    return 0 if not final_status["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
