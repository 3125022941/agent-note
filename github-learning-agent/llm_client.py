"""
LLM 客户端模块

使用 LLM 生成学习笔记
"""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from openai import OpenAI


class LLMClient:
    """LLM 客户端，用于生成学习笔记"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = "deepseek-chat",
    ):
        """
        初始化 LLM 客户端

        Args:
            api_key: API 密钥，默认从环境变量读取
            base_url: API 地址，默认使用 DeepSeek
            model: 模型名称
        """
        load_dotenv()

        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("LLM_BASE_URL") or "https://api.deepseek.com"
        self.model = model

        if not self.api_key:
            raise ValueError("未设置 API 密钥，请设置 DEEPSEEK_API_KEY 或 OPENAI_API_KEY 环境变量")

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    def generate_learning_notes(
        self,
        repo_info: dict,
        file_tree: list[dict],
        analysis: dict,
        file_contents: dict[str, str],
    ) -> str:
        """
        生成 Markdown 格式的学习笔记

        Args:
            repo_info: 项目信息
            file_tree: 文件树
            analysis: 分析结果
            file_contents: 关键文件内容

        Returns:
            Markdown 格式的学习笔记
        """
        # 读取 prompt 模板
        prompt_path = Path(__file__).parent / "prompts" / "analyze.txt"
        if prompt_path.exists():
            template = prompt_path.read_text(encoding="utf-8")
        else:
            template = self._get_default_template()

        # 格式化文件树
        file_tree_str = "\n".join([
            f"- {item['path']} ({item.get('type', 'file')})"
            for item in file_tree[:30]
        ])

        # 格式化文件内容摘要
        contents_summary = []
        for filename, content in list(file_contents.items())[:5]:
            # 截取前 500 字符
            preview = content[:500] + "..." if len(content) > 500 else content
            contents_summary.append(f"### {filename}\n```\n{preview}\n```\n")
        file_contents_str = "\n".join(contents_summary)

        # 格式化分析结果
        modules_str = "\n".join([
            f"- **{m['name']}**: {m['description']}"
            for m in analysis.get("modules", [])[:10]
        ])

        frameworks_str = ", ".join(analysis.get("frameworks", [])) or "未检测到特定框架"
        languages_str = ", ".join(analysis.get("languages", [])) or "未知"

        # 填充模板
        prompt = template.format(
            repo_name=repo_info.get("name", ""),
            repo_description=repo_info.get("description", ""),
            language=languages_str,
            stars=repo_info.get("stars", 0),
            file_tree=file_tree_str,
            file_contents_summary=file_contents_str,
            modules=modules_str,
            frameworks=frameworks_str,
        )

        # 调用 LLM
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "你是一个专业的编程教育专家，善于用通俗易懂的语言讲解代码，帮助零基础学习者理解复杂的概念。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=4000,
        )

        return response.choices[0].message.content

    def _get_default_template(self) -> str:
        """获取默认模板"""
        return """你是一个专业的代码分析师。请分析以下 GitHub 项目的结构和代码，为零基础学习者生成详细的学习笔记。

## 项目信息

项目名称：{repo_name}
项目描述：{repo_description}
编程语言：{language}
Star数：{stars}

## 项目文件结构

{file_tree}

## 关键文件内容摘要

{file_contents_summary}

## 分析要求

请生成一份 Markdown 格式的学习笔记，包含：

1. **项目概述**：这是什么项目，解决什么问题
2. **技术栈分析**：使用的技术栈和框架
3. **项目结构**：目录结构和各部分作用
4. **核心模块**：主要模块及其功能
5. **学习路径建议**：适合零基础学习者的学习顺序
6. **关键知识点**：代码中的重要概念和模式
7. **快速上手**：如何运行这个项目

请用通俗易懂的语言讲解，适合零基础学习者理解。
"""


def main():
    """测试 LLM 客户端"""
    load_dotenv()

    client = LLMClient()

    # 模拟数据
    repo_info = {
        "name": "test-repo",
        "description": "A test repository",
        "stars": 100,
    }

    result = client.generate_learning_notes(
        repo_info=repo_info,
        file_tree=[{"path": "test.py", "type": "file"}],
        analysis={"modules": [], "frameworks": [], "languages": ["Python"]},
        file_contents={"test.py": "print('hello')"},
    )

    print(result)


if __name__ == "__main__":
    main()
