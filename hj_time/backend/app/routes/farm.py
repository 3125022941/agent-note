"""Farm REST routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db import get_session
from app.repositories import farm_repo
from app.schemas.api import FarmOut, FarmUpdate

router = APIRouter(prefix="/farm", tags=["farm"])


@router.get("", response_model=FarmOut)
def get_farm(session: Session = Depends(get_session)) -> FarmOut:
    farm = farm_repo.get_farm(session)
    return FarmOut.model_validate(farm)


@router.patch("", response_model=FarmOut)
def update_farm(req: FarmUpdate, session: Session = Depends(get_session)) -> FarmOut:
    farm = farm_repo.update_farm(session, req)
    return FarmOut.model_validate(farm)


@router.post("/reward", response_model=FarmOut)
def reward(session: Session = Depends(get_session)) -> FarmOut:
    farm = farm_repo.reward_for_completion(session)
    return FarmOut.model_validate(farm)
