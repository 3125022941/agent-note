"""Agent graph 构建 + 运行服务（含对话持久化）。"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from sqlmodel import Session

from app.agent.prompts import build_system_prompt
from app.agent.tools import build_tools
from app.repositories import conversation_repo


def build_agent(llm: BaseChatModel, session: Session, system_prompt: str):
    """构建 ReAct agent。create_agent 内部循环等价于
    understand→plan→execute→respond，支持 tool calling。"""
    tools = build_tools(session)
    return create_agent(llm, tools, system_prompt=system_prompt)


def _load_history(session: Session, conversation_id: str | None, limit: int = 10):
    """从库中取最近 N 条对话消息，转为 LangChain message 注入上下文。"""
    if not conversation_id:
        return [], None
    conv = conversation_repo.get_conversation(session, conversation_id)
    if conv is None:
        return [], None
    msgs = conversation_repo.recent_messages(session, conversation_id, limit=limit)
    history = []
    for m in msgs:
        if m.role == "user":
            history.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            history.append(AIMessage(content=m.content))
    return history, conv


def run_agent(
    llm: BaseChatModel,
    session: Session,
    user_input: str,
    conversation_id: str | None = None,
    time_zone: str = "Asia/Shanghai",
) -> dict:
    """运行一轮 agent，返回最终回复 + tool 事件流，并落库对话。

    返回: {"conversation_id": str, "reply": str, "tool_events": list[dict]}
    """
    now = datetime.now(timezone.utc)
    system_prompt = build_system_prompt(now, time_zone)

    history, conv = _load_history(session, conversation_id)

    # 新建会话（若未提供）
    if conv is None:
        title = user_input[:20] if user_input else "新对话"
        conv = conversation_repo.create_conversation(session, title)

    agent = build_agent(llm, session, system_prompt)

    messages = history + [HumanMessage(content=user_input)]

    tool_events: list[dict] = []
    final_reply = ""

    # 用 stream 模式收集事件（阶段3 改为 SSE 直推）；recursion_limit 防死循环
    for chunk in agent.stream(
        {"messages": messages},
        stream_mode="updates",
        config={"recursion_limit": 10},
    ):
        for node_name, state_update in chunk.items():
            if "messages" not in state_update:
                continue
            for msg in state_update["messages"]:
                # tool call
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        tool_events.append({
                            "type": "tool_call",
                            "tool": tc.get("name"),
                            "args": tc.get("args", {}),
                        })
                # tool result
                if msg.__class__.__name__ == "ToolMessage":
                    try:
                        result = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    except (json.JSONDecodeError, TypeError):
                        result = msg.content
                    tool_events.append({
                        "type": "tool_result",
                        "tool": msg.name,
                        "result": result,
                    })
                # final AIMessage (no tool calls)
                elif isinstance(msg, AIMessage) and not getattr(msg, "tool_calls", None):
                    final_reply = msg.content

    if not final_reply:
        final_reply = "（agent 未返回文本回复）"

    # 落库对话：user + assistant
    conversation_repo.add_message(session, conv.id, "user", user_input)
    conversation_repo.add_message(
        session,
        conv.id,
        "assistant",
        final_reply,
        tool_events=json.dumps(tool_events, ensure_ascii=False) if tool_events else None,
    )

    return {
        "conversation_id": conv.id,
        "reply": final_reply,
        "tool_events": tool_events,
    }
