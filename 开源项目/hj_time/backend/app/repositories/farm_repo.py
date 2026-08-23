"""FarmState repository (singleton id=1)."""
from __future__ import annotations

from sqlmodel import Session, select

from app.models import FarmState
from app.schemas.api import FarmUpdate


def get_farm(session: Session) -> FarmState:
    farm = session.get(FarmState, 1)
    if farm is None:
        farm = FarmState(id=1)
        session.add(farm)
        session.commit()
        session.refresh(farm)
    return farm


def update_farm(session: Session, req: FarmUpdate) -> FarmState:
    farm = get_farm(session)
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(farm, field, value)
    session.add(farm)
    session.commit()
    session.refresh(farm)
    return farm


def reward_for_completion(session: Session) -> FarmState:
    farm = get_farm(session)
    farm.reward_for_completion()
    session.add(farm)
    session.commit()
    session.refresh(farm)
    return farm
