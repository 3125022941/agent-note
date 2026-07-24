"""Chat route. SSE 流式返回 agent 执行过程。

事件协议（text/event-stream）：
    event: thinking
    data: {"text": "..."}

    event: tool_call
    data: {"tool": "...", "args": {...}}

    event: tool_result
    data: {"tool": "...", "result": {...}}

    event: message
    data: {"text": "..."}

    event: done
    data: {"conversation_id": "..."}

    event: error
    data: {"message": "..."}
"""
from __future__ import annotations

import json
from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel import Session

from app.agent.graph import stream_agent
from app.db import get_session
from app.schemas.api import ChatRequest
from app.services.llm_factory import build_llm

router = APIRouter(prefix="/chat", tags=["chat"])


def _sse(event_type: str, data: dict) -> str:
    """编码单条 SSE 事件。"""
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _stream(
    llm, session: Session, message: str, conversation_id: str | None, time_zone: str
) -> Iterator[str]:
    """把 stream_agent 的事件流转为 SSE 文本流。"""
    try:
        for ev in stream_agent(
            llm, session, user_input=message,
            conversation_id=conversation_id, time_zone=time_zone,
        ):
            t = ev.get("type", "")
            if t == "thinking":
                yield _sse("thinking", {"text": ev.get("text", "")})
            elif t == "tool_call":
                yield _sse("tool_call", {"tool": ev.get("tool"), "args": ev.get("args", {})})
            elif t == "tool_result":
                yield _sse("tool_result", {"tool": ev.get("tool"), "result": ev.get("result")})
            elif t == "message":
                yield _sse("message", {"text": ev.get("text", "")})
            elif t == "done":
                yield _sse("done", {"conversation_id": ev.get("conversation_id", "")})
            elif t == "error":
                yield _sse("error", {"message": ev.get("message", "")})
    except Exception as e:  # noqa: BLE001
        yield _sse("error", {"message": f"流式传输失败: {e}"})


@router.post("")
def chat(req: ChatRequest, session: Session = Depends(get_session)) -> StreamingResponse:
    """流式对话端点。返回 text/event-stream。"""
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message 不能为空")
    try:
        llm = build_llm(session=session)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"LLM 不可用: {e}") from e

    return StreamingResponse(
        _stream(llm, session, req.message, req.conversation_id, req.time_zone),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # 禁用 nginx 缓冲
        },
    )
