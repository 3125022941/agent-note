"""Chat route. 阶段2 为非流式 POST；阶段3 改为 SSE 流式。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.agent.graph import run_agent
from app.db import get_session
from app.schemas.api import ChatRequest, ChatResponse
from app.services.llm_factory import build_llm

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest, session: Session = Depends(get_session)) -> ChatResponse:
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message 不能为空")
    try:
        llm = build_llm()
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"LLM 不可用: {e}") from e

    try:
        result = run_agent(
            llm,
            session,
            user_input=req.message,
            conversation_id=req.conversation_id,
            time_zone=req.time_zone,
        )
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"agent 执行失败: {e}") from e

    return ChatResponse(**result)
