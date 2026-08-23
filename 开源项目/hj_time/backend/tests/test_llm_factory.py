"""LLM factory tests."""
from __future__ import annotations

import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.repositories import config_repo
from app.services import llm_factory


@pytest.fixture()
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s
    SQLModel.metadata.drop_all(engine)


def test_build_llm_reads_deepseek_config_from_database(
    session: Session, monkeypatch: pytest.MonkeyPatch
):
    calls: list[dict] = []

    class FakeChatDeepSeek:
        def __init__(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDIAN_LLM_PROVIDER", raising=False)
    monkeypatch.setattr(llm_factory, "ChatDeepSeek", FakeChatDeepSeek)
    config_repo.set_config(session, "llm_provider", "deepseek")
    config_repo.set_config(session, "deepseek_api_key", "db-key")

    llm = llm_factory.build_llm(session=session)

    assert isinstance(llm, FakeChatDeepSeek)
    assert calls == [{
        "model": "deepseek-chat",
        "api_key": "db-key",
        "temperature": 0.3,
    }]
