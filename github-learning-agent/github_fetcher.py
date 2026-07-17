"""
GitHub 项目获取模块

负责克隆 GitHub 项目、获取项目信息、解析文件结构
"""

import os
import re
import shutil
from pathlib import Path
from typing import Optional

import git


class GitHubFetcher:
    """获取 GitHub 项目代码"""

    def __init__(self, cache_dir: str = "./repos_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def parse_repo_url(self, repo_url: str) -> tuple[str, str]:
        """
        解析 GitHub URL，提取 owner 和 repo 名

        支持格式：
        - https://github.com/owner/repo
        - https://github.com/owner/repo.git
        - github.com/owner/repo
        - owner/repo
        """
        # 移除 .git 后缀
        repo_url = re.sub(r'\.git$', '', repo_url)

        # 提取 owner/repo
        patterns = [
            r'github\.com[/:]([^/]+)/([^/]+)',
            r'^([^/]+)/([^/]+)$',
        ]

        for pattern in patterns:
            match = re.search(pattern, repo_url)
            if match:
                return match.group(1), match.group(2)

        raise ValueError(f"无法解析 GitHub URL: {repo_url}")

    def clone_repo(self, repo_url: str, force: bool = False) -> str:
        """
        克隆项目到本地缓存目录

        Args:
            repo_url: GitHub 仓库 URL 或 owner/repo 格式
            force: 是否强制重新克隆

        Returns:
            本地项目路径
        """
        owner, repo = self.parse_repo_url(repo_url)
        local_path = self.cache_dir / owner / repo

        if local_path.exists() and not force:
            print(f"使用缓存: {local_path}")
            return str(local_path)

        # 删除旧目录（如果存在）
        if local_path.exists():
            shutil.rmtree(local_path)

        # 完整 URL
        full_url = f"https://github.com/{owner}/{repo}.git"

        print(f"正在克隆: {full_url}")
        git.Repo.clone_from(full_url, local_path)
        print(f"克隆完成: {local_path}")

        return str(local_path)

    def get_repo_info(self, repo_url: str) -> dict:
        """
        获取项目基本信息（通过 GitHub API）

        Returns:
            包含项目信息的字典
        """
        import requests

        owner, repo = self.parse_repo_url(repo_url)
        api_url = f"https://api.github.com/repos/{owner}/{repo}"

        try:
            response = requests.get(api_url, timeout=10)
            response.raise_for_status()
            data = response.json()

            return {
                "name": data.get("name", ""),
                "full_name": data.get("full_name", ""),
                "description": data.get("description", ""),
                "language": data.get("language", ""),
                "stars": data.get("stargazers_count", 0),
                "forks": data.get("forks_count", 0),
                "watchers": data.get("watchers_count", 0),
                "owner": owner,
                "repo": repo,
            }
        except requests.RequestException as e:
            print(f"获取项目信息失败: {e}")
            return {
                "name": repo,
                "full_name": f"{owner}/{repo}",
                "description": "",
                "language": "",
                "stars": 0,
                "forks": 0,
                "watchers": 0,
                "owner": owner,
                "repo": repo,
            }

    def get_file_tree(self, local_path: str, max_depth: int = 3, max_files: int = 100) -> list[dict]:
        """
        获取项目文件树

        Args:
            local_path: 本地项目路径
            max_depth: 最大递归深度
            max_files: 最大文件数量

        Returns:
            文件树列表
        """
        root = Path(local_path)
        files = []

        def walk_dir(path: Path, depth: int = 0):
            if depth > max_depth or len(files) >= max_files:
                return

            try:
                for item in sorted(path.iterdir()):
                    # 跳过隐藏目录和特定目录
                    if item.name.startswith('.') or item.name in ['__pycache__', 'node_modules', '.git']:
                        continue

                    if item.is_file():
                        files.append({
                            "path": str(item.relative_to(root)),
                            "type": "file",
                            "size": item.stat().st_size,
                        })
                    elif item.is_dir():
                        files.append({
                            "path": str(item.relative_to(root)) + "/",
                            "type": "dir",
                        })
                        walk_dir(item, depth + 1)
            except PermissionError:
                pass

        walk_dir(root)
        return files[:max_files]

    def read_file(self, file_path: str, max_size: int = 50000) -> str:
        """
        读取文件内容

        Args:
            file_path: 文件路径
            max_size: 最大读取大小（字节）

        Returns:
            文件内容
        """
        try:
            path = Path(file_path)
            if path.stat().st_size > max_size:
                return f"[文件过大 ({path.stat().st_size} bytes)，已截断]\n" + path.read_text(encoding='utf-8')[:max_size]

            return path.read_text(encoding='utf-8')
        except Exception as e:
            return f"[读取失败: {e}]"

    def read_multiple_files(self, local_path: str, extensions: list[str] = None, max_files: int = 10) -> dict[str, str]:
        """
        读取多个关键文件

        Args:
            local_path: 本地项目路径
            extensions: 要读取的文件扩展名，如 ['.py', '.md', '.json']
            max_files: 最大文件数量

        Returns:
            文件名到内容的字典
        """
        if extensions is None:
            extensions = ['.py', '.md', '.txt', '.json', '.yaml', '.yml']

        root = Path(local_path)
        result = {}

        # 优先读取根目录的重要文件
        priority_files = ['README.md', 'README.txt', 'setup.py', 'pyproject.toml', 'package.json', 'requirements.txt']

        for pf in priority_files:
            pf_path = root / pf
            if pf_path.exists() and pf not in result:
                content = self.read_file(str(pf_path))
                if not content.startswith('[读取失败'):
                    result[pf] = content
                if len(result) >= max_files:
                    break

        # 按扩展名补充
        for ext in extensions:
            for file_path in root.rglob(f'*{ext}'):
                if len(result) >= max_files:
                    break

                rel_path = str(file_path.relative_to(root))

                # 跳过缓存目录
                if '__pycache__' in rel_path or 'node_modules' in rel_path:
                    continue

                if rel_path not in result:
                    content = self.read_file(str(file_path))
                    if not content.startswith('[读取失败'):
                        result[rel_path] = content

        return result


def main():
    """测试 GitHubFetcher"""
    fetcher = GitHubFetcher()

    # 测试解析 URL
    test_urls = [
        "https://github.com/jackfrued/Python-100-Days",
        "github.com/jackfrued/Python-100-Days.git",
        "jackfrued/Python-100-Days",
    ]

    print("URL 解析测试:")
    for url in test_urls:
        try:
            owner, repo = fetcher.parse_repo_url(url)
            print(f"  {url} -> {owner}/{repo}")
        except Exception as e:
            print(f"  {url} -> 错误: {e}")


if __name__ == "__main__":
    main()
