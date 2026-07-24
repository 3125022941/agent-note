"""Agent graph 构建 + 流式运行服务（含对话持久化）。

事件类型（供 SSE 直推）：
- {"type": "thinking", "text": "..."}            agent 节点开始/思考
- {"type": "tool_call", "tool": "...", "args": {}}  LLM 决定调用 tool
- {"type": "tool_result", "tool": "...", "result": {}}  tool 执行结果
- {"type": "message", "text": "..."}             最终面向用户的回复
- {"type": "done", "conversation_id": "..."}     完成
- {"type": "error", "message": "..."}            出错
"""
from __future__ import annotations

import json
from collections.abc import Iterator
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


def _parse_tool_result(content) -> dict | str:
    try:
        return json.loads(content) if isinstance(content, str) else content
    except (json.JSONDecodeError, TypeError):
        return content


def stream_agent(
    llm: BaseChatModel,
    session: Session,
    user_input: str,
    conversation_id: str | None = None,
    time_zone: str = "Asia/Shanghai",
) -> Iterator[dict]:
    """流式运行 agent，yield 事件 dict。完成后落库对话。

    最后一定 yield 一个 done 事件（含 conversation_id）或 error 事件。
    """
    now = datetime.now(timezone.utc)
    system_prompt = build_system_prompt(now, time_zone)

    history, conv = _load_history(session, conversation_id)

    # 新建会话（若未提供）
    if conv is None:
        title = user_input[:20] if user_input else "新对话"
        conv = conversation_repo.create_conversation(session, title)

    try:
        agent = build_agent(llm, session, system_prompt)
    except Exception as e:  # noqa: BLE001
        yield {"type": "error", "message": f"agent 构建失败: {e}"}
        return

    messages = history + [HumanMessage(content=user_input)]

    yield {"type": "thinking", "text": f"当前时间 {now.isoformat()}，时区 {time_zone}"}

    tool_events: list[dict] = []
    final_reply = ""

    try:
        for chunk in agent.stream(
            {"messages": messages},
            stream_mode="updates",
            config={"recursion_limit": 10},
        ):
            for node_name, state_update in chunk.items():
                if not isinstance(state_update, dict) or "messages" not in state_update:
                    continue
                for msg in state_update["messages"]:
                    # tool call
                    if hasattr(msg, "tool_calls") and msg.tool_calls:
                        for tc in msg.tool_calls:
                            ev = {
                                "type": "tool_call",
                                "tool": tc.get("name"),
                                "args": tc.get("args", {}),
                            }
                            tool_events.append(ev)
                            yield ev
                    # tool result
                    if msg.__class__.__name__ == "ToolMessage":
                        ev = {
                            "type": "tool_result",
                            "tool": msg.name,
                            "result": _parse_tool_result(msg.content),
                        }
                        tool_events.append(ev)
                        yield ev
                    # final AIMessage (no tool calls)
                    elif isinstance(msg, AIMessage) and not getattr(msg, "tool_calls", None):
                        final_reply = msg.content
                        yield {"type": "message", "text": final_reply}
    except Exception as e:  # noqa: BLE001
        yield {"type": "error", "message": f"agent 执行失败: {e}"}
        return

    if not final_reply:
        final_reply = "（agent 未返回文本回复）"
        yield {"type": "message", "text": final_reply}

    # 落库对话：user + assistant（含 tool_events）
    conversation_repo.add_message(session, conv.id, "user", user_input)
    conversation_repo.add_message(
        session,
        conv.id,
        "assistant",
        final_reply,
        tool_events=json.dumps(tool_events, ensure_ascii=False) if tool_events else None,
    )

    yield {"type": "done", "conversation_id": conv.id}


def run_agent(
    llm: BaseChatModel,
    session: Session,
    user_input: str,
    conversation_id: str | None = None,
    time_zone: str = "Asia/Shanghai",
) -> dict:
    """非流式便捷封装：消费 stream_agent 全部事件，返回最终结果。

    保留给不需要流式的调用方（如未来 CLI）。
    """
    reply = ""
    tool_events: list[dict] = []
    conv_id = ""
    error: str | None = None

    for ev in stream_agent(
        llm, session, user_input, conversation_id=conversation_id, time_zone=time_zone
    ):
        t = ev.get("type")
        if t == "message":
            reply = ev.get("text", "")
        elif t in ("tool_call", "tool_result"):
            tool_events.append(ev)
        elif t == "done":
            conv_id = ev.get("conversation_id", "")
        elif t == "error":
            error = ev.get("message", "")

    if error:
        raise RuntimeError(error)

    return {
        "conversation_id": conv_id,
        "reply": reply,
        "tool_events": tool_events,
    }
