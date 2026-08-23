"""Config REST routes (runtime key/value store)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db import get_session
from app.repositories import config_repo
from app.schemas.api import ConfigOut, ConfigUpdate

router = APIRouter(prefix="/config", tags=["config"])


@router.get("", response_model=dict[str, str])
def get_all_config(session: Session = Depends(get_session)) -> dict[str, str]:
    return config_repo.get_config_dict(session)


@router.put("/{key}", response_model=ConfigOut)
def set_config(
    key: str, req: ConfigUpdate, session: Session = Depends(get_session)
) -> ConfigOut:
    row = config_repo.set_config(session, key, req.value)
    return ConfigOut.model_validate(row)


@router.get("/{key}", response_model=ConfigOut)
def get_config(key: str, session: Session = Depends(get_session)) -> ConfigOut:
    from fastapi import HTTPException

    value = config_repo.get_config(session, key)
    if value is None:
        raise HTTPException(status_code=404, detail="Config key not found")
    return ConfigOut(key=key, value=value)
