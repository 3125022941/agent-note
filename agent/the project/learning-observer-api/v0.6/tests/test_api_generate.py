import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app


def test_generate_opportunity_returns_full_objects(monkeypatch):
    def fake_run_observer_workflow(signal: str, source: str | None, note: str | None):
        return {
            "observation_summary": "Observed an AI Agent knowledge workflow signal.",
            "category": "技术趋势",
            "score": 4,
            "reason": "This signal connects personal knowledge management with agent workflows.",
            "project_suggestion": "Build a small demo that turns one note into one learning task.",
            "content_idea": "Write about how AI Agents change personal knowledge workflows.",
        }

    monkeypatch.setattr("services.run_observer_workflow", fake_run_observer_workflow)

    with TestClient(app) as client:
        response = client.post(
            "/opportunities/generate",
            json={
                "signal": "我最近反复关注 AI Agent 管理 Obsidian 知识库",
                "source": "chat",
                "note": "想做成一个小工具",
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["event"]
    assert data["opportunity"]
    assert data["observation"]
    assert data["task"]

    assert data["opportunity"]["category"]
    assert isinstance(data["opportunity"]["score"], int)
    assert 1 <= data["opportunity"]["score"] <= 5
    assert data["opportunity"]["reason"]
    assert data["opportunity"]["project_suggestion"]
    assert data["opportunity"]["content_idea"]

    assert data["observation"]["summary"]
    assert data["task"]["title"]
    assert data["task"]["status"] == "todo"
