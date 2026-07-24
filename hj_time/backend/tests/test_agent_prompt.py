"""Agent prompt behavior tests."""
from __future__ import annotations

from datetime import datetime, timezone

from app.agent.prompts import build_system_prompt


def test_system_prompt_prioritizes_conversation_agent_flow():
    prompt = build_system_prompt(
        datetime(2026, 7, 24, 7, 0, tzinfo=timezone.utc),
        "Asia/Shanghai",
    )

    assert "用户在对话里说安排时，优先理解并调用 create_item" in prompt
    assert "可以称呼用户“老大”" in prompt
    assert "创建或改期后，用清单总结当前安排" in prompt
    assert "不要主动推荐 ICS 或导入日历" in prompt
