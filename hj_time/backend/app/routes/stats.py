"""Stats REST routes (heatmap aggregation)."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.db import get_session
from app.repositories import stats_repo
from app.schemas.api import HeatmapPoint

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/heatmap", response_model=list[HeatmapPoint])
def heatmap(
    date_from: date = Query(..., description="起始日期 YYYY-MM-DD"),
    date_to: date = Query(..., description="结束日期 YYYY-MM-DD"),
    tz: str = Query("Asia/Shanghai", description="用户时区"),
    session: Session = Depends(get_session),
) -> list[HeatmapPoint]:
    """返回日期范围内每日完成数 / 计划数。"""
    points = stats_repo.heatmap(session, date_from, date_to, tz)
    return [HeatmapPoint(**p) for p in points]
