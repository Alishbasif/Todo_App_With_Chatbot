"""Pydantic request/response schemas for the Chat endpoint.

Shapes match specs/005-ai-chatbot-mcp/contracts/chat-api.md exactly.
`user_id` is never accepted from the request body — it is always derived
from the verified JWT (FR-007), matching the tasks API convention.
"""

from typing import Any

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    """Request body for POST /api/{user_id}/chat (FR-001..FR-005, FR-016)."""

    conversation_id: int | None = Field(default=None)
    message: str = Field(..., min_length=1)

    @field_validator("message")
    @classmethod
    def _message_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("message must not be empty")
        return stripped


class ChatResponse(BaseModel):
    """Response body shape for a chat turn (contracts/chat-api.md)."""

    conversation_id: int
    response: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
