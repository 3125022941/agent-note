import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workflow import run_observer_workflow
from observer_nodes import VALID_CATEGORIES


def test_run_observer_workflow_uses_llm_nodes(monkeypatch):
    calls = []

    def fake_call_json_llm(system_prompt: str, user_prompt: str) -> dict:
        calls.append((system_prompt, user_prompt))

        if len(calls) == 1:
            return {
                "observation_summary": "观察到用户在关注 AI Agent 管理 Obsidian 知识库。"
            }

        if len(calls) == 2:
            return {
                "category": "技术趋势",
                "score": 4,
                "reason": "这个信号说明个人知识管理正在和 Agent 工作流结合。"
            }

        if len(calls) == 3:
            return {
                "project_suggestion": "做一个最小 Demo：把一条 Obsidian 笔记转成学习任务。"
            }

        return {
            "content_idea": "写一篇文章：为什么 AI Agent 会改变个人知识管理。"
        }

    monkeypatch.setattr("observer_nodes.call_json_llm", fake_call_json_llm)

    result = run_observer_workflow(
        signal="我最近反复关注 AI Agent 管理 Obsidian 知识库",
        source="chat",
        note="想做成一个小工具",
    )

    assert len(calls) == 4

    assert result["observation_summary"] == "观察到用户在关注 AI Agent 管理 Obsidian 知识库。"
    assert result["category"] in VALID_CATEGORIES
    assert result["category"] == "技术趋势"
    assert result["score"] == 4
    assert isinstance(result["score"], int)
    assert result["reason"] == "这个信号说明个人知识管理正在和 Agent 工作流结合。"
    assert result["project_suggestion"] == "做一个最小 Demo：把一条 Obsidian 笔记转成学习任务。"
    assert result["content_idea"] == "写一篇文章：为什么 AI Agent 会改变个人知识管理。"


def test_run_observer_workflow_reports_missing_llm_fields(monkeypatch):
    def fake_call_json_llm(system_prompt: str, user_prompt: str) -> dict:
        return {
            "summary": "这个字段名是错的"
        }

    monkeypatch.setattr("observer_nodes.call_json_llm", fake_call_json_llm)

    with pytest.raises(ValueError) as exc_info:
        run_observer_workflow(
            signal="我最近反复关注 AI Agent 管理 Obsidian 知识库",
            source="chat",
            note="想做成一个小工具",
        )

    assert "extract_observation_node missing fields: observation_summary" in str(exc_info.value)

def test_run_observer_workflow_reports_missing_classify_fields(monkeypatch):
    calls = []

    def fake_call_json_llm(system_prompt: str, user_prompt: str) -> dict:
        calls.append((system_prompt, user_prompt))

        if len(calls) == 1:
            return {
                "observation_summary": "观察到用户在关注 AI Agent 管理 Obsidian 知识库。"
            }

        return {
            "category": "技术趋势"
        }

    monkeypatch.setattr("observer_nodes.call_json_llm", fake_call_json_llm)

    with pytest.raises(ValueError) as exc_info:
        run_observer_workflow(
            signal="我最近反复关注 AI Agent 管理 Obsidian 知识库",
            source="chat",
            note="想做成一个小工具",
        )

    assert "classify_and_score_node missing fields: score, reason" in str(exc_info.value)

def test_run_observer_workflow_reports_missing_project_fields(monkeypatch):
    calls = []

    def fake_call_json_llm(system_prompt: str, user_prompt: str) -> dict:
        calls.append((system_prompt, user_prompt))

        if len(calls) == 1:
            return {
                "observation_summary": "观察到用户在关注 AI Agent 管理 Obsidian 知识库。"
            }

        if len(calls) == 2:
            return {
                "category": "技术趋势",
                "score": 4,
                "reason": "这个信号说明个人知识管理正在和 Agent 工作流结合。"
            }

        return {
            "project": "这个字段名是错的"
        }

    monkeypatch.setattr("observer_nodes.call_json_llm", fake_call_json_llm)

    with pytest.raises(ValueError) as exc_info:
        run_observer_workflow(
            signal="我最近反复关注 AI Agent 管理 Obsidian 知识库",
            source="chat",
            note="想做成一个小工具",
        )

    assert "generate_project_node missing fields: project_suggestion" in str(exc_info.value)

def test_run_observer_workflow_reports_missing_content_fields(monkeypatch):
    calls = []

    def fake_call_json_llm(system_prompt: str, user_prompt: str) -> dict:
        calls.append((system_prompt, user_prompt))

        if len(calls) == 1:
            return {
                "observation_summary": "观察到用户在关注 AI Agent 管理 Obsidian 知识库。"
            }

        if len(calls) == 2:
            return {
                "category": "技术趋势",
                "score": 4,
                "reason": "这个信号说明个人知识管理正在和 Agent 工作流结合。"
            }

        if len(calls) == 3:
            return {
                "project_suggestion": "做一个最小 Demo：把一条 Obsidian 笔记转成学习任务。"
            }

        return {
            "idea": "这个字段名是错的"
        }

    monkeypatch.setattr("observer_nodes.call_json_llm", fake_call_json_llm)

    with pytest.raises(ValueError) as exc_info:
        run_observer_workflow(
            signal="我最近反复关注 AI Agent 管理 Obsidian 知识库",
            source="chat",
            note="想做成一个小工具",
        )

    assert "generate_content_node missing fields: content_idea" in str(exc_info.value)