"""Chat orchestration — the 7-step stateless cycle (Constitution VI).

Routes call only this module (Constitution III: routes -> services ->
repositories). `_run_agent` is the one seam that talks to the OpenAI
Agents SDK / MCP subprocess; tests monkeypatch it (via the `fake_agent_turn`
fixture in tests/conftest.py) so the rest of this module's logic —
conversation resolution, history loading, persistence, isolation — is
fully covered without ever calling a live LLM (research.md R7/R12).
"""

import json
from dataclasses import dataclass, field
from typing import Any

from fastapi import HTTPException, status
from sqlmodel import Session

from app.agents.chat_agent import build_agent, build_mcp_server
from app.db.models import Message
from app.repositories import conversation_repository

_CONVERSATION_NOT_FOUND = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="Conversation not found",
)


@dataclass
class AgentTurnResult:
    """The result of one agent turn, decoupled from Agents-SDK internals
    so tests can construct it directly without touching the real SDK."""

    final_output: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ChatResult:
    """Return shape for `send_message` — maps directly onto ChatResponse."""

    conversation_id: int
    response: str
    tool_calls: list[dict[str, Any]]


def _build_agent_input(history: list[Message], new_message: str) -> list[dict[str, str]]:
    """History + the new user message, oldest first (FR-012, research.md R5)."""
    agent_input = [{"role": message.role, "content": message.content} for message in history]
    agent_input.append({"role": "user", "content": new_message})
    return agent_input


def _safe_arguments(raw_item: Any) -> dict[str, Any]:
    """Best-effort extraction of a tool call's arguments for the API
    response's `tool_calls` field (debugging/transparency only — never
    used for authorization, per research.md R3)."""
    if isinstance(raw_item, dict):
        raw_arguments = raw_item.get("arguments")
    else:
        raw_arguments = getattr(raw_item, "arguments", None)
    if raw_arguments is None:
        return {}
    if isinstance(raw_arguments, dict):
        return raw_arguments
    try:
        return json.loads(raw_arguments)
    except (TypeError, ValueError):
        return {}


def _extract_tool_calls(new_items: list[Any]) -> list[dict[str, Any]]:
    """Pair each tool_call_item with its tool_call_output_item, in order."""
    calls: list[dict[str, Any]] = []
    pending: dict[str | None, dict[str, Any]] = {}
    order: list[str | None] = []

    for item in new_items:
        item_type = getattr(item, "type", None)
        if item_type == "tool_call_item":
            call_id = item.call_id
            pending[call_id] = {
                "tool": item.tool_name,
                "arguments": _safe_arguments(item.raw_item),
            }
            order.append(call_id)
        elif item_type == "tool_call_output_item":
            raw_item = item.raw_item
            call_id = raw_item.get("call_id") if isinstance(raw_item, dict) else getattr(
                raw_item, "call_id", None
            )
            entry = pending.pop(call_id, {"tool": None, "arguments": {}})
            entry["result"] = item.output
            calls.append(entry)

    return calls


async def _run_agent(user_id: str, agent_input: list[dict[str, str]]) -> AgentTurnResult:
    """Run the Gemini-backed agent for one turn, with the MCP tool server
    scoped to `user_id` (research.md R2/R3). Monkeypatched in tests."""
    from agents import Runner  # local import keeps this the single real dependency edge

    mcp_server = build_mcp_server(user_id)
    async with mcp_server:
        agent = build_agent(mcp_server)
        result = await Runner.run(agent, agent_input)

    return AgentTurnResult(
        final_output=result.final_output,
        tool_calls=_extract_tool_calls(result.new_items),
    )


async def send_message(
    session: Session, *, user_id: str, conversation_id: int | None, message: str
) -> ChatResult:
    """The stateless 7-step chat cycle (Constitution VI, contracts/chat-api.md).

    `message` is assumed already validated non-empty by `ChatRequest`
    (FR-016) — this function does not re-validate it.
    """
    conversation = conversation_repository.get_or_create(
        session, user_id=user_id, conversation_id=conversation_id
    )
    if conversation is None:
        raise _CONVERSATION_NOT_FOUND

    history = conversation_repository.list_messages(session, conversation_id=conversation.id)
    conversation_repository.add_message(
        session, conversation_id=conversation.id, user_id=user_id, role="user", content=message
    )

    agent_input = _build_agent_input(history, message)
    turn = await _run_agent(user_id, agent_input)

    conversation_repository.add_message(
        session,
        conversation_id=conversation.id,
        user_id=user_id,
        role="assistant",
        content=turn.final_output,
    )

    return ChatResult(
        conversation_id=conversation.id,
        response=turn.final_output,
        tool_calls=turn.tool_calls,
    )
