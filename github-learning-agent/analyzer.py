"""
项目分析模块

分析项目结构、技术栈、核心模块
"""

import re
from pathlib import Path
from typing import Optional


class ProjectAnalyzer:
    """分析项目结构和代码"""

    # 常见编程语言映射
    EXTENSION_TO_LANGUAGE = {
        '.py': 'Python',
        '.js': 'JavaScript',
        '.ts': 'TypeScript',
        '.jsx': 'JavaScript (React)',
        '.tsx': 'TypeScript (React)',
        '.java': 'Java',
        '.go': 'Go',
        '.rs': 'Rust',
        '.rb': 'Ruby',
        '.php': 'PHP',
        '.cpp': 'C++',
        '.c': 'C',
        '.cs': 'C#',
        '.swift': 'Swift',
        '.kt': 'Kotlin',
        '.scala': 'Scala',
        '.r': 'R',
        '.m': 'Objective-C',
        '.vue': 'Vue',
        '.html': 'HTML',
        '.css': 'CSS',
        '.scss': 'SCSS',
        '.json': 'JSON',
        '.yaml': 'YAML',
        '.yml': 'YAML',
        '.md': 'Markdown',
        '.txt': 'Text',
    }

    # 常见框架检测模式
    FRAMEWORK_PATTERNS = {
        'FastAPI': [r'from fastapi import', r'import fastapi', r'FastAPI\('],
        'Flask': [r'from flask import', r'import flask', r'Flask\('],
        'Django': [r'from django', r'import django', r'Django'],
        'PyTorch': [r'import torch', r'from torch'],
        'TensorFlow': [r'import tensorflow', r'from tensorflow'],
        'React': [r"from 'react'", r'import React', r'useState'],
        'Vue': [r"from 'vue'", r'Vue.createApp'],
        'Angular': [r'@angular/core', r'NgModule'],
        'Node.js': [r'"express"', r"'express'", r'http\.createServer'],
        'LangChain': [r'from langchain', r'import langchain'],
        'LangGraph': [r'from langgraph', r'import langgraph'],
        'Next.js': [r"'next", r'"next'],
    }

    # 目录重要性评分
    IMPORTANT_DIRS = {
        'src': 10,
        'lib': 8,
        'core': 9,
        'app': 8,
        'api': 7,
        'models': 6,
        'views': 6,
        'controllers': 7,
        'services': 7,
        'utils': 5,
        'helpers': 5,
        'tests': 4,
        'test': 4,
        'docs': 3,
        'examples': 5,
        'example': 5,
    }

    def detect_language(self, file_tree: list[dict]) -> list[str]:
        """
        检测项目使用的编程语言

        Returns:
            语言列表，按使用量排序
        """
        language_count = {}

        for item in file_tree:
            if item.get("type") == "file":
                path = item.get("path", "")
                ext = Path(path).suffix.lower()
                lang = self.EXTENSION_TO_LANGUAGE.get(ext)
                if lang:
                    language_count[lang] = language_count.get(lang, 0) + 1

        # 按数量排序
        sorted_langs = sorted(language_count.items(), key=lambda x: x[1], reverse=True)
        return [lang for lang, _ in sorted_langs]

    def detect_frameworks(self, file_contents: dict[str, str]) -> list[str]:
        """
        检测项目使用的框架

        Returns:
            框架列表
        """
        found_frameworks = set()

        for filename, content in file_contents.items():
            for framework, patterns in self.FRAMEWORK_PATTERNS.items():
                for pattern in patterns:
                    if re.search(pattern, content):
                        found_frameworks.add(framework)
                        break

        return list(found_frameworks)

    def analyze_file_tree(self, file_tree: list[dict]) -> dict:
        """
        分析文件树，识别核心模块和目录结构

        Returns:
            分析结果字典
        """
        dirs = {}
        files_by_ext = {}

        for item in file_tree:
            path = item.get("path", "")

            if item.get("type") == "dir":
                # 提取目录名
                dir_name = path.rstrip('/').split('/')[-1]
                importance = self.IMPORTANT_DIRS.get(dir_name, 5)
                dirs[dir_name] = {
                    "path": path,
                    "importance": importance,
                }
            else:
                # 按扩展名统计文件
                ext = Path(path).suffix.lower()
                files_by_ext[ext] = files_by_ext.get(ext, 0) + 1

        return {
            "directories": dirs,
            "files_by_extension": files_by_ext,
        }

    def identify_key_modules(self, file_tree: list[dict], analysis: dict) -> list[dict]:
        """
        识别核心模块

        Returns:
            核心模块列表
        """
        modules = []
        dirs = analysis.get("directories", {})

        # 按重要性排序目录
        sorted_dirs = sorted(
            dirs.items(),
            key=lambda x: x[1].get("importance", 5),
            reverse=True
        )

        for name, info in sorted_dirs[:10]:
            modules.append({
                "name": name,
                "path": info.get("path", ""),
                "description": self._guess_module_description(name),
            })

        return modules

    def _guess_module_description(self, module_name: str) -> str:
        """根据模块名猜测描述"""
        descriptions = {
            'src': '源代码目录，项目的主要代码',
            'lib': '库代码，可复用的组件',
            'core': '核心模块，项目的主要逻辑',
            'app': '应用代码',
            'api': 'API 接口定义',
            'models': '数据模型',
            'views': '视图层代码',
            'controllers': '控制器',
            'services': '服务层',
            'utils': '工具函数',
            'helpers': '辅助函数',
            'tests': '测试代码',
            'test': '测试代码',
            'docs': '文档',
            'examples': '示例代码',
            'example': '示例代码',
            'config': '配置文件',
            'configs': '配置文件',
            'scripts': '脚本文件',
            'tools': '工具脚本',
        }
        return descriptions.get(module_name.lower(), f'{module_name} 模块')

    def analyze_dependencies(self, file_contents: dict[str, str]) -> dict:
        """
        分析项目依赖

        Returns:
            依赖信息
        """
        deps = {
            "python": [],
            "javascript": [],
            "other": [],
        }

        for filename, content in file_contents.items():
            filename_lower = filename.lower()

            # Python requirements
            if 'requirements.txt' in filename_lower or filename_lower.endswith('.txt'):
                deps["python"].extend(self._parse_python_deps(content))

            # Python pyproject.toml
            if 'pyproject.toml' in filename_lower:
                deps["python"].extend(self._parse_python_deps(content))

            # JavaScript package.json
            if 'package.json' in filename_lower:
                deps["javascript"].extend(self._parse_js_deps(content))

        # 去重
        for key in deps:
            deps[key] = list(set(deps[key]))

        return deps

    def _parse_python_deps(self, content: str) -> list[str]:
        """解析 Python 依赖"""
        deps = []
        for line in content.split('\n'):
            line = line.strip()
            # 跳过注释和空行
            if not line or line.startswith('#'):
                continue
            # 跳过 editable install
            if line.startswith('-e ') or line.startswith('--'):
                continue
            # 提取包名
            match = re.match(r'^([a-zA-Z0-9_-]+)', line)
            if match:
                deps.append(match.group(1))
        return deps

    def _parse_js_deps(self, content: str) -> list[str]:
        """解析 JavaScript 依赖"""
        deps = []
        try:
            import json
            data = json.loads(content)
            deps.extend(data.get('dependencies', {}).keys())
            deps.extend(data.get('devDependencies', {}).keys())
        except (json.JSONDecodeError, TypeError):
            pass
        return deps

    def analyze(self, file_tree: list[dict], file_contents: dict[str, str]) -> dict:
        """
        综合分析项目

        Returns:
            完整分析结果
        """
        # 检测语言
        languages = self.detect_language(file_tree)

        # 检测框架
        frameworks = self.detect_frameworks(file_contents)

        # 分析文件树
        tree_analysis = self.analyze_file_tree(file_tree)

        # 识别核心模块
        modules = self.identify_key_modules(file_tree, tree_analysis)

        # 分析依赖
        dependencies = self.analyze_dependencies(file_contents)

        return {
            "languages": languages,
            "frameworks": frameworks,
            "modules": modules,
            "dependencies": dependencies,
            "file_count": len(file_tree),
            "analysis": tree_analysis,
        }


def main():
    """测试分析器"""
    from github_fetcher import GitHubFetcher

    fetcher = GitHubFetcher()
    analyzer = ProjectAnalyzer()

    # 克隆一个测试项目
    repo_url = "https://github.com/jackfrued/Python-100-Days"
    local_path = fetcher.clone_repo(repo_url)

    # 获取文件树和内容
    file_tree = fetcher.get_file_tree(local_path, max_depth=3, max_files=50)
    file_contents = fetcher.read_multiple_files(local_path, max_files=5)

    # 分析
    result = analyzer.analyze(file_tree, file_contents)

    print("\n=== 分析结果 ===")
    print(f"语言: {result['languages']}")
    print(f"框架: {result['frameworks']}")
    print(f"模块: {[m['name'] for m in result['modules']]}")
    print(f"文件数: {result['file_count']}")


if __name__ == "__main__":
    main()
