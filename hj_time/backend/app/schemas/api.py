"""Pydantic request/response schemas for the REST API."""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class ItemType(str, Enum):
    calendar = "calendar"
    todo = "todo"
    memo = "memo"


class ItemStatus(str, Enum):
    open = "open"
    completed = "completed"


class ItemSource(str, Enum):
    user = "user"
    external_calendar = "external_calendar"
    agent = "agent"


class FarmOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    nutrients: int
    growth_stage: int
    is_visible: bool


class FarmUpdate(BaseModel):
    nutrients: int | None = None
    growth_stage: int | None = None
    is_visible: bool | None = None


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    type: str
    title: str
    scheduled_at: datetime | None = None
    duration_minutes: int | None = None
    time_zone: str | None = None
    priority: int | None = None
    recurrence: str | None = None
    status: str
    tags: list[str] = []
    created_at: datetime
    updated_at: datetime
    source_conversation_id: str | None = None
    source: str
    external_source_id: str | None = None
    external_event_id: str | None = None
    is_read_only: bool = False
    last_imported_at: datetime | None = None
    external_removed_at: datetime | None = None
    reminded_at: datetime | None = None


class ItemCreate(BaseModel):
    type: ItemType = ItemType.todo
    title: str
    scheduled_at: datetime | None = None
    duration_minutes: int | None = None
    time_zone: str | None = None
    priority: int | None = None
    recurrence: str | None = None
    tags: list[str] = []
    source: ItemSource = ItemSource.user
    external_source_id: str | None = None
    external_event_id: str | None = None
    is_read_only: bool = False


class ItemUpdate(BaseModel):
    title: str | None = None
    type: ItemType | None = None
    scheduled_at: datetime | None = None
    duration_minutes: int | None = None
    time_zone: str | None = None
    priority: int | None = None
    recurrence: str | None = None
    status: ItemStatus | None = None
    tags: list[str] | None = None
    is_read_only: bool | None = None


class ConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    key: str
    value: str


class ConfigUpdate(BaseModel):
    value: str


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str | None = None
    created_at: datetime
    updated_at: datetime


class ConversationMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    role: str
    content: str
    tool_events: str | None = None
    created_at: datetime


class ConversationDetail(BaseModel):
    conversation: ConversationOut
    messages: list[ConversationMessageOut]


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    time_zone: str = "Asia/Shanghai"


class ToolEvent(BaseModel):
    type: str  # tool_call / tool_result
    tool: str | None = None
    args: dict | None = None
    result: dict | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    tool_events: list[dict] = []
