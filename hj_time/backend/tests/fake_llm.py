"""测试用 fake LLM：支持 bind_tools 和预设 tool_call 响应序列。"""
from __future__ import annotations

from collections.abc import Iterator

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import PrivateAttr


class FakeToolCallingLLM(BaseChatModel):
    """按预设序列返回 AIMessage 的 fake LLM。

    用法: FakeToolCallingLLM(responses=[AIMessage(..., tool_calls=[...]), AIMessage("回复")])
    bind_tools 返回 self（忽略实际 tools 定义）。
    """

    responses: list[AIMessage]
    _index: int = PrivateAttr(default=0)

    def bind_tools(self, tools, **kwargs):  # type: ignore[override]
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:  # type: ignore[override]
        idx = self._index
        if idx >= len(self.responses):
            # 超出预设序列时返回兜底回复，避免无限循环
            msg = AIMessage(content="（fake LLM 回复耗尽）")
        else:
            msg = self.responses[idx]
            self._index += 1
        return ChatResult(generations=[ChatGeneration(message=msg)])

    @property
    def _llm_type(self) -> str:
        return "fake-tool-calling"
