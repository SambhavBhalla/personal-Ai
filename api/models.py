from typing import Any

from pydantic import BaseModel, Field


class ConversationRequest(BaseModel):
    conversation_id: str | None = Field(default=None, min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=20_000)


class MessageResponse(BaseModel):
    conversation_id: str
    user_message: str
    assistant_message: str


class ToolExecutionRequest(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolExecutionResponse(BaseModel):
    name: str
    result: Any
