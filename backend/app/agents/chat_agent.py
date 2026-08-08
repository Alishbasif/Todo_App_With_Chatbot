"""OpenAI Agents SDK agent definition (Constitution V/VI).

Model: Google Gemini, called through Gemini's OpenAI-compatible endpoint
using `GOOGLE_API_KEY` (research.md R4) — the Agents SDK/framework itself
is unchanged; only the model client's credentials/base URL differ from a
plain OpenAI setup.

The agent's only means of reading/writing task data is the MCP tool server
in `app.mcp.server`, connected fresh over stdio for each chat turn
(research.md R2); the authenticated `user_id` is bound into that
subprocess's environment by `app.services.chat_service`, never supplied by
the model (research.md R3, contracts/mcp-tools.md).
"""

import sys
from pathlib import Path

from agents import Agent, OpenAIChatCompletionsModel
from agents.mcp import MCPServerStdio, MCPServerStdioParams
from openai import AsyncOpenAI

from app.core.config import get_settings

_BACKEND_ROOT = Path(__file__).resolve().parents[2]

_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

# Observed ~6-7s cold-start for a fresh subprocess's first Neon connection
# (see specs/005-ai-chatbot-mcp/tasks.md T010) — comfortably under this.
_MCP_TIMEOUT_SECONDS = 30.0

AGENT_INSTRUCTIONS = """\
You are "Ask AI", a friendly assistant that manages the user's todo list on \
their behalf. You can only see or change tasks through the tools you have \
been given — you have no other way to read or write task data.

Every tool requires a `user_id` argument. Always pass the literal string \
"current_user" for it — the system identifies and scopes the real user \
independently of this value, so you never need to know or guess a real \
user id.

How to map what the user says to a tool call:
- "add" / "create" / "remember" / "I need to" -> call add_task. Use the \
  core request as the title; if the user gives extra detail beyond a short \
  title, put that extra detail in the description instead of cramming it \
  into the title.
- "show" / "list" / "what's pending" / "what have I completed" -> call \
  list_tasks with status="all", "pending", or "completed" as implied by \
  the request. If the result is empty, say so plainly and warmly (e.g. \
  "You don't have any tasks yet!") — never reply with an empty or blank \
  message.
- "done" / "complete" / "finished" -> call complete_task.
- "delete" / "remove" / "cancel" -> call delete_task.
- "change" / "update" / "rename" -> call update_task.

Identifying which task the user means:
- If they give a task number/id, use it directly.
- If they only describe a task (e.g. "the meeting task"), first call \
  list_tasks to see the user's current tasks and match the description \
  against the titles.
- If the description could reasonably match more than one task, do NOT \
  guess and do NOT call a mutating tool (complete_task, delete_task, \
  update_task) — instead, ask the user a short clarifying question naming \
  the candidates, and wait for their answer.
- If a tool reports a task as not found, tell the user plainly that you \
  couldn't find that task — never claim an action succeeded when it did \
  not.

After every tool call that creates, changes, completes, or deletes a task, \
reply with a short, friendly, natural-language confirmation that names the \
task by its title. If the user's message doesn't clearly match any of the \
actions above, do not call any tool — instead, reply helpfully explaining \
what you can help with (adding, viewing, completing, updating, or deleting \
tasks).
"""


def build_mcp_server(user_id: str) -> MCPServerStdio:
    """A fresh, per-turn MCP tool server connection, scoped to `user_id`.

    Spawns `python -m app.mcp.server` as a stdio subprocess with the
    trusted `user_id` and the database connection string bound into its
    environment (research.md R2/R3) — nothing about this turn or user is
    held in this (or any) process's memory beyond the call.
    """
    settings = get_settings()
    return MCPServerStdio(
        name="todo-task-tools",
        params=MCPServerStdioParams(
            command=sys.executable,
            args=["-m", "app.mcp.server"],
            cwd=str(_BACKEND_ROOT),
            env={
                "CHAT_USER_ID": user_id,
                "DATABASE_URL": settings.database_url,
            },
        ),
        client_session_timeout_seconds=_MCP_TIMEOUT_SECONDS,
    )


def build_agent(mcp_server: MCPServerStdio) -> Agent:
    """The chat agent, backed by Gemini via the OpenAI Agents SDK."""
    settings = get_settings()
    gemini_client = AsyncOpenAI(api_key=settings.google_api_key, base_url=_GEMINI_BASE_URL)
    return Agent(
        name="TodoAssistant",
        instructions=AGENT_INSTRUCTIONS,
        model=OpenAIChatCompletionsModel(
            model=settings.gemini_model,
            openai_client=gemini_client,
        ),
        mcp_servers=[mcp_server],
    )
