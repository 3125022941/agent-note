# workflow.py

from typing import Optional
from pydantic import BaseModel

from observer_nodes import (
    extract_observation_node,
    classify_and_score_node,
    generate_project_node,
    generate_content_node,
)


class ObserverWorkflowState(BaseModel):
    signal: str
    source: Optional[str] = None
    note: Optional[str] = None

    observation_summary: Optional[str] = None
    category: Optional[str] = None
    score: Optional[int] = None
    reason: Optional[str] = None
    project_suggestion: Optional[str] = None
    content_idea: Optional[str] = None


def run_observer_workflow(signal: str, source: str | None, note: str | None):
    state = ObserverWorkflowState(
        signal=signal,
        source=source,
        note=note,
    )

    state = extract_observation_node(state)
    state = classify_and_score_node(state)
    state = generate_project_node(state)
    state = generate_content_node(state)

    return {
        "category": state.category,
        "score": int(state.score),
        "reason": state.reason,
        "project_suggestion": state.project_suggestion,
        "content_idea": state.content_idea,
        "observation_summary": state.observation_summary,
    }