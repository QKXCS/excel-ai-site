from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SessionResponse(BaseModel):
    session_id: str


class FileResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    file_id: str
    original_name: str
    file_schema: dict[str, Any] = Field(alias="schema")
    preview: list[dict[str, Any]]


class PlanRequest(BaseModel):
    session_id: str
    file_ids: list[str]
    prompt: str


class PlanResponse(BaseModel):
    task_id: str
    plan: dict[str, Any]


class ExecuteResponse(BaseModel):
    task_id: str
    status: str
    outputs: dict[str, Any]
    error_message: str | None = None


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    session_id: str
    file_ids: list[str] = []
    messages: list[ChatMessage] = []
    question: str


class ChatResponse(BaseModel):
    reply: str
    suggested_prompt: str = ""
    suggestions: list[str] = []
    mode: str
