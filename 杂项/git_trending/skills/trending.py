import json
import math
import os
import re
from datetime import date, datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from openai import OpenAI
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont


ROOT_DIR = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT_DIR / "asset"
TODAY = date.today()
DATE_STR = TODAY.isoformat()
DEEPSEEK_API_KEY = os.getenv(
    "DEEPSEEK_API_KEY",
    "sk-64def66e3fd449608ec95fa477c204fc",
)
AVATAR_REFERENCE_PATH = ASSET_DIR / "reference_avatar.png"


def output_path_for(target_date: date, prefix: str, suffix: str) -> Path:
    return ASSET_DIR / f"{prefix}_{target_date.isoformat()}.{suffix}"


def output_path(prefix: str, suffix: str) -> Path:
    return output_path_for(TODAY, prefix, suffix)


def fetch_trending_html() -> str:
    response = requests.get(
        "https://github.com/trending?since=daily",
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30,
    )
    response.raise_for_status()
    return response.text


def clean_text(node) -> str:
    if not node:
        return ""
    return " ".join(node.get_text(" ", strip=True).split())


def parse_repos(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    repos = []

    for article in soup.select("article.Box-row"):
        link = article.select_one("h2 a")
        if not link or not link.get("href"):
            continue

        repo_name = link["href"].strip().strip("/")
        description = clean_text(article.select_one("p")) or "暂无描述"
        language = clean_text(article.select_one('span[itemprop="programmingLanguage"]')) or "Unknown"
        stars_today = clean_text(article.select_one("span.d-inline-block.float-sm-right")) or "0 stars today"

        stat_links = article.select("a.Link--muted")
        stars_total = clean_text(stat_links[0]) if len(stat_links) >= 1 else "0"
        forks = clean_text(stat_links[1]) if len(stat_links) >= 2 else "0"

        repos.append(
            {
                "name": repo_name,
                "url": f"https://github.com/{repo_name}",
                "description": description,
                "language": language,
                "stars_today": stars_today,
                "stars_total": stars_total,
                "forks": forks,
            }
        )

    return repos


def save_json(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def summarize_repos(repos: list[dict], api_key: str) -> str:
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    repo_lines = []
    for repo in repos[:15]:
        repo_lines.append(
            f"- {repo['name']} | {repo['language']} | {repo['stars_today']} | {repo['description']}"
        )

    prompt = (
        "下面是今天 GitHub Trending 的热门项目。"
        "请用中文写一份适合日报发布的摘要，先总结今天的整体趋势，"
        "再重点介绍最值得关注的 5 个项目。"
        "每个项目用 2 句话说明它做什么、为什么值得关注。"
        "最后补一个“完整项目列表”小节，按项目名、语言、今日 star、简介列出。"
        f"\n\n{chr(10).join(repo_lines)}"
    )

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
    )
    return response.choices[0].message.content.strip()


def build_fallback_summary(repos: list[dict], error: str, target_date: date | None = None) -> str:
    target_date = target_date or TODAY
    lines = [
        f"# GitHub Trending 日报 ({target_date.isoformat()})",
        "",
        "## 摘要生成失败",
        f"- 原因：{error}",
        "- 处理：已保留原始项目列表，可在恢复 API 后重新生成摘要。",
        "",
        "## Top 5 项目",
    ]

    for index, repo in enumerate(repos[:5], start=1):
        lines.extend(
            [
                f"### {index}. {repo['name']}",
                f"- 语言：{repo['language']}",
                f"- 今日热度：{repo['stars_today']}",
                f"- 简介：{repo['description']}",
            ]
        )

    lines.append("")
    lines.append("## 完整项目列表")
    for repo in repos:
        lines.append(
            f"- {repo['name']} | {repo['language']} | {repo['stars_today']} | {repo['description']}"
        )
    return "\n".join(lines)


def build_report(summary_text: str, repos: list[dict], target_date: date | None = None) -> str:
    target_date = target_date or TODAY
    header = [
        f"# GitHub Trending 日报 ({target_date.isoformat()})",
        "",
        "## 抓取说明",
        f"- 生成时间：{datetime.now().isoformat(timespec='seconds')}",
        f"- 项目数量：{len(repos)}",
        "",
    ]
    return "\n".join(header) + summary_text.strip() + "\n"


def extract_top_names(repos: list[dict], count: int = 5) -> list[str]:
    return [repo["name"] for repo in repos[:count]]


def extract_featured_names_from_summary(summary_text: str, count: int = 5) -> list[str]:
    matches = []
    for line in summary_text.splitlines():
        if not line.lstrip().startswith("###"):
            continue
        match = re.search(r"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", line)
        if match:
            matches.append(match.group(1))
    return matches[:count]


def short_display_name(repo_name: str, limit: int = 18) -> str:
    short_name = repo_name.split("/")[-1]
    if len(short_name) <= limit:
        return short_name
    return short_name[: limit - 1] + "…"


def build_cover_prompt(
    repos: list[dict],
    featured_names: list[str] | None = None,
    target_date: date | None = None,
) -> dict:
    target_date = target_date or TODAY
    names = featured_names[:5] if featured_names else extract_top_names(repos, count=5)
    names_text = "、".join(names)
    return {
        "date": target_date.isoformat(),
        "headline_top": "本周的",
        "headline_main": "GitHub",
        "subtitle": "大家在关注什么好东西",
        "top_repos": names,
        "display_repos": names,
        "avatar_reference_path": str(AVATAR_REFERENCE_PATH),
        "prompt": (
            "请渲染一张 4:5 竖版黑金科技封面，构图尽量贴近参考图："
            "顶部细金线与中心强光，下落的金色光束；中部为白色‘本周的’、"
            "金色超大‘GitHub’、白色副标题‘大家在关注什么好东西’；"
            "底部是圆角描金黑卡片，按 2+1+2 放置五个仓库名，中心项目金色放大；"
            f"左下角显示日期，右下角使用固定人物头像徽标。项目名依次是：{names_text}。"
        ),
    }


def load_font(size: int, bold: bool = False, mono: bool = False):
    candidates = []
    if mono:
        candidates.extend(
            [
                r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
                r"C:\Windows\Fonts\courbd.ttf" if bold else r"C:\Windows\Fonts\cour.ttf",
            ]
        )
    elif bold:
        candidates.extend(
            [
                r"C:\Windows\Fonts\msyhbd.ttc",
                r"C:\Windows\Fonts\simhei.ttf",
                r"C:\Windows\Fonts\simsun.ttc",
            ]
        )
    else:
        candidates.extend(
            [
                r"C:\Windows\Fonts\msyh.ttc",
                r"C:\Windows\Fonts\simsun.ttc",
                r"C:\Windows\Fonts\arial.ttf",
            ]
        )

    for candidate in candidates:
        if os.path.exists(candidate):
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def fit_font(text: str, max_width: int, start_size: int, bold: bool = False, mono: bool = False):
    if not text:
        return load_font(start_size, bold=bold, mono=mono)
    probe = ImageDraw.Draw(Image.new("RGB", (16, 16)))
    size = start_size
    while size >= 16:
        font = load_font(size, bold=bold, mono=mono)
        width = probe.textbbox((0, 0), text, font=font)[2]
        if width <= max_width:
            return font
        size -= 2
    return load_font(16, bold=bold, mono=mono)


def draw_centered_text(draw: ImageDraw.ImageDraw, center_x: int, top_y: int, text: str, font, fill, **kwargs):
    bbox_kwargs = {}
    if "stroke_width" in kwargs:
        bbox_kwargs["stroke_width"] = kwargs["stroke_width"]
    bbox = draw.textbbox((0, 0), text, font=font, **bbox_kwargs)
    width = bbox[2] - bbox[0]
    draw.text((center_x - width / 2, top_y), text, font=font, fill=fill, **kwargs)


def gold_gradient(size: tuple[int, int]) -> Image.Image:
    width, height = size
    image = Image.new("RGBA", size)
    pixels = image.load()
    for y in range(height):
        ratio_y = y / max(1, height - 1)
        for x in range(width):
            ratio_x = x / max(1, width - 1)
            shimmer = 0.5 + 0.5 * math.sin(ratio_x * math.pi * 3.0)
            mix = (0.65 * (1 - ratio_y)) + (0.35 * shimmer)
            r = int(203 + 40 * mix)
            g = int(161 + 28 * mix)
            b = int(84 + 16 * mix)
            pixels[x, y] = (r, g, b, 255)
    return image


def apply_text_mask(base: Image.Image, text: str, position: tuple[int, int], font, **kwargs):
    mask = Image.new("L", base.size, 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.text(position, text, font=font, fill=255, **kwargs)
    overlay = Image.new("RGBA", base.size, 0)
    gradient = gold_gradient(base.size)
    overlay = Image.composite(gradient, overlay, mask)
    base.alpha_composite(overlay)


def draw_textured_card(draw: ImageDraw.ImageDraw, image: Image.Image, box: tuple[int, int, int, int], outline_color):
    x1, y1, x2, y2 = box
    card = Image.new("RGBA", image.size, (0, 0, 0, 0))
    card_draw = ImageDraw.Draw(card)
    card_draw.rounded_rectangle(box, radius=34, fill=(16, 16, 16, 228), outline=outline_color, width=3)

    texture = Image.new("RGBA", image.size, (0, 0, 0, 0))
    texture_draw = ImageDraw.Draw(texture)
    for offset in range(y1 + 8, y2, 6):
        alpha = 10 if (offset // 6) % 2 == 0 else 6
        texture_draw.line((x1 + 4, offset, x2 - 4, offset), fill=(255, 255, 255, alpha), width=1)
    blurred = texture.filter(ImageFilter.GaussianBlur(0.35))
    card = Image.alpha_composite(card, blurred)
    image.alpha_composite(card)

    draw.rounded_rectangle(box, radius=34, outline=outline_color, width=3)
    divider_y1 = y1 + 130
    divider_y2 = y2 - 130
    draw.line((x1 + 34, divider_y1, x2 - 34, divider_y1), fill=(108, 84, 37), width=2)
    draw.line((x1 + 34, divider_y2, x2 - 34, divider_y2), fill=(108, 84, 37), width=2)
    draw.line((540, y1 + 54, 540, divider_y1 - 26), fill=(77, 65, 41), width=2)
    draw.line((540, divider_y2 + 26, 540, y2 - 54), fill=(77, 65, 41), width=2)


def draw_top_glow(image: Image.Image):
    width, height = image.size
    glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(glow)
    center_x, center_y = width // 2, 42

    for radius, alpha in [(230, 18), (165, 42), (100, 90), (42, 185)]:
        draw.ellipse(
            (center_x - radius, center_y - radius, center_x + radius, center_y + radius),
            fill=(233, 178, 70, alpha),
        )

    for x in range(center_x - 4, center_x + 5, 2):
        draw.line((x, 50, x, 470), fill=(233, 178, 70, 80), width=2)

    for x in range(center_x - 90, center_x + 91, 18):
        draw.line((x, 60, x, 360), fill=(172, 126, 39, 28), width=1)

    draw.arc((115, 28, width - 115, 300), start=197, end=343, fill=(145, 96, 28, 34), width=2)
    draw.line((50, 56, width - 50, 56), fill=(214, 166, 77, 220), width=2)
    image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4)))


def paste_avatar(image: Image.Image, path: Path):
    if not path.exists():
        return
    avatar = Image.open(path).convert("RGBA")
    avatar.thumbnail((155, 185))
    image.alpha_composite(avatar, (905, 1168))


def render_cover_image(prompt_payload: dict, path: Path, target_date: date | None = None) -> None:
    target_date = target_date or TODAY
    width, height = 1080, 1350
    image = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    draw = ImageDraw.Draw(image)

    draw_top_glow(image)

    title_top_font = load_font(122, bold=True)
    title_main_font = load_font(138, bold=True)
    subtitle_font = load_font(54, bold=True)
    repo_font = load_font(29, mono=True)
    repo_center_font = load_font(44, bold=True, mono=True)
    footer_font = load_font(24, mono=True)
    handle_font = load_font(28, bold=False)

    white = "#f8f8f5"
    gold = "#d9ac57"
    gold_dark = "#8f6a2e"

    draw_centered_text(
        draw,
        width // 2,
        255,
        prompt_payload["headline_top"],
        title_top_font,
        white,
        stroke_width=1,
        stroke_fill="#dfdfdf",
    )

    headline = prompt_payload["headline_main"]
    bbox = draw.textbbox((0, 0), headline, font=title_main_font)
    headline_x = width // 2 - (bbox[2] - bbox[0]) / 2
    headline_y = 486
    draw.text((headline_x + 2, headline_y + 6), headline, font=title_main_font, fill=(85, 56, 14))
    apply_text_mask(image, headline, (headline_x, headline_y), title_main_font)

    draw_centered_text(draw, width // 2, 760, prompt_payload["subtitle"], subtitle_font, white)

    draw.ellipse((528, 867, 552, 891), fill=gold)
    draw_textured_card(draw, image, (66, 930, 1014, 1224), outline_color=(191, 144, 65, 255))

    labels = prompt_payload.get("display_repos") or prompt_payload["top_repos"]
    labels = labels + [""] * max(0, 5 - len(labels))

    top_positions = [(278, 985, labels[1]), (785, 985, labels[2])]
    for center_x, y, text in top_positions:
        font = fit_font(text, max_width=390, start_size=29, mono=True)
        draw_centered_text(draw, center_x, y, text, font, white)

    center_text = labels[0]
    center_font = fit_font(center_text, max_width=690, start_size=44, bold=True, mono=True)
    center_bbox = draw.textbbox((0, 0), center_text, font=center_font)
    center_x = width // 2 - (center_bbox[2] - center_bbox[0]) / 2
    center_y = 1070
    draw.text((center_x + 2, center_y + 3), center_text, font=center_font, fill=(90, 61, 19))
    apply_text_mask(image, center_text, (center_x, center_y), center_font)

    bottom_positions = [(278, 1165, labels[3]), (785, 1165, labels[4])]
    for center_x, y, text in bottom_positions:
        font = fit_font(text, max_width=390, start_size=29, mono=True)
        draw_centered_text(draw, center_x, y, text, font, white)

    date_label = target_date.strftime("%Y.%m.%d")
    draw.text((62, 1300), date_label, font=footer_font, fill=gold)
    draw.line((62, 1338, 162, 1338), fill=gold_dark, width=3)
    draw.text((675, 1293), "@九尾的ai日记", font=handle_font, fill=white)

    paste_avatar(image, Path(prompt_payload["avatar_reference_path"]))

    final_image = image.convert("RGB")
    path.parent.mkdir(parents=True, exist_ok=True)
    final_image.save(path)


def run(target_date: date | None = None) -> int:
    target_date = target_date or TODAY
    date_str = target_date.isoformat()
    status = {
        "date": date_str,
        "steps": {
            "fetch_trending": {"success": False},
            "save_raw_list": {"success": False},
            "deepseek_summary": {"success": False},
            "save_markdown": {"success": False},
            "save_cover_prompt": {"success": False},
            "save_cover_image": {"success": False},
            "send_email": {"success": False, "skipped": True, "reason": "按要求不发送邮件"},
        },
        "outputs": {},
        "errors": [],
    }

    try:
        html = fetch_trending_html()
        repos = parse_repos(html)
        if not repos:
            raise RuntimeError("GitHub Trending 页面解析结果为空")
        status["steps"]["fetch_trending"]["success"] = True
    except Exception as exc:
        status["errors"].append(f"抓取 GitHub Trending 失败：{exc}")
        save_json(output_path_for(target_date, "run_status", "json"), status)
        return 1

    raw_path = output_path_for(target_date, "trending_raw", "json")
    save_json(raw_path, repos)
    status["steps"]["save_raw_list"]["success"] = True
    status["outputs"]["raw_list"] = str(raw_path)

    summary_error = None
    try:
        summary_text = summarize_repos(repos, DEEPSEEK_API_KEY)
        status["steps"]["deepseek_summary"]["success"] = True
    except Exception as exc:
        summary_error = str(exc)
        status["errors"].append(f"DeepSeek 摘要生成失败：{summary_error}")
        summary_text = build_fallback_summary(repos, summary_error, target_date=target_date)
        status["steps"]["deepseek_summary"]["success"] = False
        status["steps"]["deepseek_summary"]["reason"] = summary_error

    report_text = build_report(summary_text, repos, target_date=target_date)
    report_path = output_path_for(target_date, "trending", "md")
    report_path.write_text(report_text, encoding="utf-8")
    status["steps"]["save_markdown"]["success"] = True
    status["outputs"]["markdown"] = str(report_path)

    featured_names = extract_featured_names_from_summary(summary_text)
    prompt_payload = build_cover_prompt(repos, featured_names=featured_names, target_date=target_date)
    if summary_error:
        prompt_payload["summary_error"] = summary_error
    prompt_payload["featured_repo_source"] = "summary_top5" if featured_names else "trending_top5_fallback"
    prompt_path = output_path_for(target_date, "cover_prompt", "json")
    save_json(prompt_path, prompt_payload)
    status["steps"]["save_cover_prompt"]["success"] = True
    status["outputs"]["cover_prompt"] = str(prompt_path)

    cover_path = output_path_for(target_date, "cover", "png")
    try:
        render_cover_image(prompt_payload, cover_path, target_date=target_date)
        status["steps"]["save_cover_image"]["success"] = True
        status["outputs"]["cover_image"] = str(cover_path)
    except Exception as exc:
        status["errors"].append(f"封面图生成失败：{exc}")
        status["steps"]["save_cover_image"]["success"] = False
        status["steps"]["save_cover_image"]["reason"] = str(exc)

    status_path = output_path_for(target_date, "run_status", "json")
    status["outputs"]["run_status"] = str(status_path)
    save_json(status_path, status)

    print(json.dumps(status, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
