from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from workflow import ObserverWorkflowState

def call_json_llm(system_prompt: str, user_prompt: str) -> dict:
    from llm_client import call_json_llm as real_call_json_llm

    return real_call_json_llm(system_prompt, user_prompt)


VALID_CATEGORIES = [
    "技术趋势",
    "项目灵感",
    "内容选题",
    "需求信号",
    "待观察信号",
]

#字段校验，返回JSON少字段时报错
def require_fields(data: dict, fields: list[str], node_name: str) -> None:
    missing = [field for field in fields if field not in data]
    if missing:
        raise ValueError(f"{node_name} missing fields: {', '.join(missing)}")
    

def extract_observation_node(state: "ObserverWorkflowState"):
    result = call_json_llm(
        system_prompt="你是一个个人机会观察员。请只输出 JSON。",
        user_prompt=f"""
请观察下面这条信号，并提取一句简短的 observation_summary。

signal: {state.signal}
source: {state.source or "unknown"}
note: {state.note or ""}

请只返回 JSON，格式如下：
{{
  "observation_summary": "你观察到的核心现象"
}}
""",
    )
    require_fields(result, ["observation_summary"], "extract_observation_node")

    state.observation_summary = result["observation_summary"]
    return state


def classify_and_score_node(state: "ObserverWorkflowState"):
    result = call_json_llm(
        system_prompt="你是一个个人机会观察员。请只输出 JSON。",
        user_prompt=f"""
请基于下面的信号和观察，判断它属于哪一类机会，并给出 1-5 分的机会分数。

可选 category 只能是：
{", ".join(VALID_CATEGORIES)}

signal: {state.signal}
source: {state.source or "unknown"}
note: {state.note or ""}
observation_summary: {state.observation_summary or ""}

请只返回 JSON，格式如下：
{{
  "category": "技术趋势",
  "score": 4,
  "reason": "为什么这个信号值得关注"
}}
""",
    )
    require_fields(result, ["category", "score", "reason"], "classify_and_score_node")
    state.category = result["category"]
    state.score = int(result["score"])
    state.reason = result["reason"]

    return state


def generate_project_node(state: "ObserverWorkflowState"):
    result = call_json_llm(
        system_prompt="你是一个个人机会观察员。请只输出 JSON。",
        user_prompt=f"""
请基于下面的机会判断，生成一个可以立刻动手验证的最小项目建议。

signal: {state.signal}
source: {state.source or "unknown"}
note: {state.note or ""}
observation_summary: {state.observation_summary or ""}
category: {state.category or ""}
score: {state.score or ""}
reason: {state.reason or ""}

请只返回 JSON，格式如下：
{{
  "project_suggestion": "一个具体、很小、可以执行的项目验证建议"
}}
""",
    )
    require_fields(result, ["project_suggestion"], "generate_project_node")
    state.project_suggestion = result["project_suggestion"]
    return state


def generate_content_node(state: "ObserverWorkflowState"):
    result = call_json_llm(
        system_prompt="你是一个个人机会观察员。请只输出 JSON。",
        user_prompt=f"""
请基于下面的机会判断和项目建议，生成一个适合输出成文章、笔记或短内容的选题。

signal: {state.signal}
source: {state.source or "unknown"}
note: {state.note or ""}
observation_summary: {state.observation_summary or ""}
category: {state.category or ""}
score: {state.score or ""}
reason: {state.reason or ""}
project_suggestion: {state.project_suggestion or ""}

请只返回 JSON，格式如下：
{{
  "content_idea": "一个具体的内容选题"
}}
""",
    )
    require_fields(result, ["content_idea"], "generate_content_node")
    state.content_idea = result["content_idea"]
    return state