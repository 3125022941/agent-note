"""LLM provider factory. DeepSeek 默认."""
from __future__ import annotations

import os

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_deepseek import ChatDeepSeek
from sqlmodel import Session

from app.repositories import config_repo


def _get_config(session: Session | None, key: str, env_key: str) -> str:
    if session is not None:
        value = config_repo.get_config(session, key)
        if value:
            return value
    return os.getenv(env_key, "")


def build_llm(provider: str | None = None, session: Session | None = None) -> BaseChatModel:
    """构建 LLM。provider 从 AppConfig 读取或用默认 deepseek。"""
    if provider is None:
        provider = _get_config(session, "llm_provider", "CLAUDIAN_LLM_PROVIDER") or "deepseek"

    if provider == "deepseek":
        api_key = _get_config(session, "deepseek_api_key", "DEEPSEEK_API_KEY")
        return ChatDeepSeek(
            model="deepseek-chat",
            api_key=api_key,
            temperature=0.3,
        )
    raise ValueError(f"Unknown LLM provider: {provider}")
