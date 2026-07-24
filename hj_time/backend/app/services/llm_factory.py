"""LLM provider factory. DeepSeek 默认."""
from __future__ import annotations

import os

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_deepseek import ChatDeepSeek


def build_llm(provider: str | None = None) -> BaseChatModel:
    """构建 LLM。provider 从 AppConfig 读取或用默认 deepseek。"""
    if provider is None:
        provider = os.getenv("CLAUDIAN_LLM_PROVIDER", "deepseek")

    if provider == "deepseek":
        api_key = os.getenv("DEEPSEEK_API_KEY", "")
        return ChatDeepSeek(
            model="deepseek-chat",
            api_key=api_key,
            temperature=0.3,
        )
    raise ValueError(f"Unknown LLM provider: {provider}")
