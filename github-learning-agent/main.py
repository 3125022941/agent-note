#!/usr/bin/env python3
"""
GitHub 项目学习 Agent - 命令行入口

帮助零基础用户边复刻 GitHub 项目边学习知识
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from analyzer import ProjectAnalyzer
from github_fetcher import GitHubFetcher
from llm_client import LLMClient


def print_header():
    """打印标题"""
    print("=" * 60)
    print("  GitHub 项目学习 Agent")
    print("  边复刻边学习，从入门到精通")
    print("=" * 60)
    print()


def print_step(step: int, total: int, message: str):
    """打印步骤信息"""
    print(f"\n[{step}/{total}] {message}")
    print("-" * 40)


def save_learning_notes(repo_name: str, content: str, output_dir: str = "./output/learning_notes") -> str:
    """保存学习笔记到文件"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 生成文件名
    safe_name = repo_name.replace('/', '_').replace('\\', '_')
    filename = output_path / f"{safe_name}_学习笔记.md"

    filename.write_text(content, encoding='utf-8')

    return str(filename)


def learn_github_project(repo_url: str, force_redownload: bool = False):
    """
    学习一个 GitHub 项目

    Args:
        repo_url: GitHub 仓库 URL
        force_redownload: 是否强制重新下载
    """
    total_steps = 5

    # Step 1: 初始化
    print_step(1, total_steps, "初始化...")

    fetcher = GitHubFetcher()
    analyzer = ProjectAnalyzer()

    try:
        client = LLMClient()
    except ValueError as e:
        print(f"错误: {e}")
        print("\n请确保已设置 DEEPSEEK_API_KEY 环境变量：")
        print("  Windows: set DEEPSEEK_API_KEY=your-key")
        print("  macOS/Linux: export DEEPSEEK_API_KEY=your-key")
        print("\n或者创建 .env 文件，内容为：")
        print("  DEEPSEEK_API_KEY=your-key")
        sys.exit(1)

    # Step 2: 克隆项目
    print_step(2, total_steps, "克隆 GitHub 项目...")

    try:
        local_path = fetcher.clone_repo(repo_url, force=force_redownload)
    except Exception as e:
        print(f"克隆失败: {e}")
        sys.exit(1)

    # Step 3: 获取项目信息
    print_step(3, total_steps, "获取项目信息...")

    repo_info = fetcher.get_repo_info(repo_url)
    print(f"  项目: {repo_info.get('full_name', '')}")
    print(f"  描述: {repo_info.get('description', '无')}")
    print(f"  语言: {repo_info.get('language', '未知')}")
    print(f"  Stars: {repo_info.get('stars', 0)}")

    # Step 4: 分析项目
    print_step(4, total_steps, "分析项目结构...")

    file_tree = fetcher.get_file_tree(local_path, max_depth=3, max_files=100)
    print(f"  文件数: {len(file_tree)}")

    file_contents = fetcher.read_multiple_files(local_path, max_files=8)
    print(f"  读取文件: {len(file_contents)} 个")

    analysis = analyzer.analyze(file_tree, file_contents)
    print(f"  检测语言: {', '.join(analysis.get('languages', [])[:3])}")
    print(f"  检测框架: {', '.join(analysis.get('frameworks', [])[:3]) or '无'}")
    print(f"  核心模块: {', '.join([m['name'] for m in analysis.get('modules', [])[:5]])}")

    # Step 5: 生成学习笔记
    print_step(5, total_steps, "生成学习笔记（使用 AI）...")

    print("  正在调用 LLM 生成学习笔记，请稍候...")

    try:
        learning_notes = client.generate_learning_notes(
            repo_info=repo_info,
            file_tree=file_tree,
            analysis=analysis,
            file_contents=file_contents,
        )
    except Exception as e:
        print(f"生成笔记失败: {e}")
        sys.exit(1)

    # 保存笔记
    notes_path = save_learning_notes(repo_info.get('name', 'unknown'), learning_notes)

    print(f"\n{'=' * 60}")
    print("完成！")
    print(f"{'=' * 60}")
    print(f"\n学习笔记已保存到: {notes_path}")
    print("\n" + learning_notes)


def main():
    """主入口"""
    load_dotenv()
    print_header()

    # 解析命令行参数
    if len(sys.argv) < 2:
        print("用法:")
        print("  python main.py <GitHub URL>")
        print("  python main.py <owner/repo>")
        print()
        print("示例:")
        print("  python main.py https://github.com/jackfrued/Python-100-Days")
        print("  python main.py jackfrued/Python-100-Days")
        print()
        print("可选参数:")
        print("  --force: 强制重新克隆项目（不使用缓存）")
        sys.exit(1)

    repo_url = sys.argv[1]
    force_download = "--force" in sys.argv or "-f" in sys.argv

    print(f"开始学习项目: {repo_url}\n")

    learn_github_project(repo_url, force_redownload=force_download)


if __name__ == "__main__":
    main()
