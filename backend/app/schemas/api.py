from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


# --- Agent schemas ---


class AgentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    model_type: str = Field(default="claude", pattern="^claude$")
    model_name: str = Field(default="claude-sonnet-4-20250514")
    system_prompt: str = ""


class AgentResponse(BaseModel):
    id: UUID
    name: str
    model_type: str
    status: str
    system_prompt: str | None = None
    parent_agent_id: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AgentChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


class AgentStatusResponse(BaseModel):
    id: UUID
    name: str
    status: str
    summary: str = ""
    tokens: dict = Field(default_factory=lambda: {"prompt": 0, "completion": 0, "total": 0})

    model_config = {"from_attributes": True}


# --- Task schemas ---


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    priority: int = Field(default=0, ge=0)
    agent_id: UUID | None = None


class TaskUpdate(BaseModel):
    status: str | None = None
    agent_id: UUID | None = None
    priority: int | None = None


class TaskResponse(BaseModel):
    id: UUID
    title: str
    description: str | None = None
    status: str
    priority: int
    agent_id: UUID | None = None
    parent_task_id: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Stats schemas ---


class TokenUsageResponse(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float | None = None


class GlobalStatsResponse(BaseModel):
    total_agents: int = 0
    active_agents: int = 0
    total_tokens: int = 0
    agents: list[AgentStatusResponse] = Field(default_factory=list)


# --- Message schemas ---


class MessageResponse(BaseModel):
    id: UUID
    agent_id: UUID
    role: str
    content: str
    token_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Tool status schemas ---


class ToolProcessResponse(BaseModel):
    pid: int
    cpu_percent: float
    memory_mb: float
    uptime: str


class ToolStatusResponse(BaseModel):
    name: str
    type: str
    status: str
    instances: int
    processes: list[ToolProcessResponse]
