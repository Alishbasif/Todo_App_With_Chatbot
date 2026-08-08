# Owned Contract: MCP Task Tools

**Status**: Owned by this feature — this is the authoritative definition of
the 5 tools `backend/app/mcp/tools.py` implements and
`backend/app/mcp/server.py` registers, via the Official MCP SDK. Derived
from the Phase III hackathon specification's "MCP Tools Specification"
section and Constitution VI. This tool set is fixed at exactly 5 tools —
adding, removing, or renaming one requires a constitution amendment first.

## Trust boundary (read before implementing — see research.md R3)

Every tool below lists `user_id` as a parameter, matching the hackathon
specification's documented schema and examples exactly. **The
implementation MUST ignore whatever `user_id` value the model supplies and
MUST always use the authenticated `user_id` bound server-side into the MCP
subprocess's environment for this turn.** This is not optional — it is the
mechanism that makes Constitution VI's "every MCP tool call MUST be scoped
to the authenticated `user_id`" true regardless of model behavior. Every
tool implementation MUST read the trusted user id the same way (from the
bound environment/context), never from the incoming tool-call arguments.

## Common error behavior

Every tool that references an existing task by `task_id` MUST treat a
`task_id` that does not exist, or exists but belongs to a different user
(after substituting the trusted `user_id` above), as not found — returning
a structured "not found" result the agent can turn into a natural-language
explanation (FR-008), never raising an unhandled exception back through the
MCP transport.

## Tool: `add_task`

| | |
|---|---|
| Purpose | Create a new task (US1) |
| Parameters | `user_id` (string, required — see Trust boundary), `title` (string, required, 1–200 chars), `description` (string, optional, ≤1000 chars) |
| Returns | `{ "task_id": int, "status": "created", "title": string }` |
| Example input | `{"user_id": "ziakhan", "title": "Buy groceries", "description": "Milk, eggs, bread"}` |
| Example output | `{"task_id": 5, "status": "created", "title": "Buy groceries"}` |
| Delegates to | `app.repositories.task_repository.create` (same validation as the tasks REST API — FR-001) |

## Tool: `list_tasks`

| | |
|---|---|
| Purpose | Retrieve tasks for the authenticated user (US2) |
| Parameters | `user_id` (string, required — see Trust boundary), `status` (string, optional: `"all"` \| `"pending"` \| `"completed"`, default `"all"`) |
| Returns | Array of `{ "id": int, "title": string, "completed": bool }` (empty array if none — FR-002) |
| Example input | `{"user_id": "ziakhan", "status": "pending"}` |
| Example output | `[{"id": 1, "title": "Buy groceries", "completed": false}]` |
| Delegates to | `app.repositories.task_repository.list_for_user` |

## Tool: `complete_task`

| | |
|---|---|
| Purpose | Mark a task complete (US4) |
| Parameters | `user_id` (string, required — see Trust boundary), `task_id` (integer, required) |
| Returns | `{ "task_id": int, "status": "completed", "title": string }`, or a not-found result (FR-008) |
| Example input | `{"user_id": "ziakhan", "task_id": 3}` |
| Example output | `{"task_id": 3, "status": "completed", "title": "Call mom"}` |
| Delegates to | `app.repositories.task_repository.toggle_complete` (only invoked when the task is currently incomplete; already-complete is idempotent — returns the same success shape) |

## Tool: `delete_task`

| | |
|---|---|
| Purpose | Remove a task (US6) |
| Parameters | `user_id` (string, required — see Trust boundary), `task_id` (integer, required) |
| Returns | `{ "task_id": int, "status": "deleted", "title": string }`, or a not-found result (FR-008) |
| Example input | `{"user_id": "ziakhan", "task_id": 2}` |
| Example output | `{"task_id": 2, "status": "deleted", "title": "Old task"}` |
| Delegates to | `app.repositories.task_repository.delete` |

## Tool: `update_task`

| | |
|---|---|
| Purpose | Modify a task's title and/or description (US5) |
| Parameters | `user_id` (string, required — see Trust boundary), `task_id` (integer, required), `title` (string, optional, 1–200 chars), `description` (string, optional, ≤1000 chars) |
| Returns | `{ "task_id": int, "status": "updated", "title": string }`, or a not-found result (FR-008) |
| Example input | `{"user_id": "ziakhan", "task_id": 1, "title": "Buy groceries and fruits"}` |
| Example output | `{"task_id": 1, "status": "updated", "title": "Buy groceries and fruits"}` |
| Delegates to | `app.repositories.task_repository.update` |

## Agent behavior mapping (for `backend/app/agents/chat_agent.py` instructions)

| User says (pattern) | Agent MUST call |
|---|---|
| "add" / "create" / "remember" / "need to" | `add_task` |
| "show" / "list" / "what's pending" / "what have I completed" | `list_tasks` (with `status` inferred from the phrasing) |
| "done" / "complete" / "finished" | `complete_task` |
| "delete" / "remove" / "cancel" | `delete_task` (call `list_tasks` first if referenced only by description — FR-009) |
| "change" / "update" / "rename" | `update_task` |
| Reference matches more than one task | Ask a clarifying question — no tool call (FR-009) |
| Message doesn't map to any of the above | Reply helpfully — no tool call (FR-011) |

Every tool call that mutates data (`add_task`, `complete_task`,
`delete_task`, `update_task`) MUST be followed by an explicit,
human-readable confirmation naming the affected task in the same turn's
`response` (FR-010).
