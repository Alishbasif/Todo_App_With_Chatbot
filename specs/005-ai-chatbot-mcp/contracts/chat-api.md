# Owned Contract: Chat REST API

**Status**: Owned by this feature — this is the authoritative definition of
the endpoint `backend/app/routes/chat.py` implements. Derived from the Phase
III hackathon specification's "Chat API Endpoint" section, spec.md's
Functional Requirements, and Constitution V/VI.

## Authentication

Every request MUST include:

```http
Authorization: Bearer <jwt>
```

Verified identically to the existing tasks API (`app/core/security.py`,
HS256 against `BETTER_AUTH_SECRET`). A missing, malformed, expired, or
signature-invalid token returns `401 Unauthorized` before any task or
conversation data is read or modified (FR-006).

## Base path

`POST /api/{user_id}/chat`. `{user_id}` MUST match the identity decoded from
the verified JWT. A mismatch returns `404 Not Found` — not `403` — for the
same reason as the tasks API (never reveal whether data exists for another
identifier) (FR-007, FR-008).

## Request body

```json
{
  "conversation_id": 12,
  "message": "Add a task to buy groceries"
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `conversation_id` | integer | no | Omit (or `null`) to start a new conversation (US7 Scenario 3) |
| `message` | string | yes | Non-empty after trimming — FR-016 rejects empty/whitespace-only messages with `400` before any row is persisted |

## Response body (`200`)

```json
{
  "conversation_id": 12,
  "response": "Added \"Buy groceries\" to your tasks!",
  "tool_calls": [
    { "tool": "add_task", "arguments": { "title": "Buy groceries" }, "result": { "task_id": 5, "status": "created", "title": "Buy groceries" } }
  ]
}
```

| Field | Type | Notes |
|---|---|---|
| `conversation_id` | integer | The conversation this turn belongs to (newly created if none was supplied) |
| `response` | string | The assistant's natural-language reply — always present, always confirms or explains the outcome (FR-010, FR-011) |
| `tool_calls` | array | Zero or more MCP tool invocations made during this turn, for transparency/debugging; not itself a persisted entity (see data-model.md) |

## Error shape (all non-2xx responses)

```json
{ "detail": "Human-readable, non-leaking message" }
```

Matches the existing tasks API's error shape exactly (`backendspecs`
contract) — no stack traces, internal exception text, or raw model/database
errors are ever included.

## Behavior contract (the stateless 7-step cycle — Constitution VI)

1. Receive `{ conversation_id?, message }` for the authenticated `user_id`.
2. If `message` is empty/whitespace-only → `400`, no rows written (FR-016).
3. If `conversation_id` is provided but does not belong to `user_id` →
   `404`, identical to a nonexistent conversation (FR-008).
4. Load the full ordered message history for the conversation (empty if
   newly created).
5. Persist the incoming `user` message.
6. Run the agent (OpenAI Agents SDK) with the MCP tool server attached,
   passing history + new message; the agent may invoke zero or more of the
   5 MCP tools, each scoped server-side to `user_id` (never model-supplied —
   research.md R3).
7. Persist the `assistant` reply; return `conversation_id`, `response`,
   `tool_calls`.

No state from this request is retained in server memory afterward — the
very next request (same or different conversation) reconstructs everything
it needs from steps 4–5 alone (FR-014).

## Endpoint

### `POST /api/{user_id}/chat`

Send a message and get the assistant's response (US1–US7).

- **Request body**: see above
- **Response `200`**: see above
- **Response `400`**: empty/whitespace-only message (FR-016), or malformed
  request body
- **Response `401`**: no/invalid/expired token (FR-006)
- **Response `404`**: `{user_id}` path ≠ token identity, or `conversation_id`
  does not belong to this user (FR-007, FR-008)
- **Response `500`**: an action could not be completed for a reason outside
  the user's control (e.g., transient storage failure) — generic,
  non-leaking message; no partial task or message changes are left behind
  (FR-015)

## Backend responsibility summary (this feature)

| Failure mode | Response |
|---|---|
| Missing/invalid/expired token | `401`, no task/conversation data touched (US3, FR-006) |
| `{user_id}` path ≠ token identity | `404`, indistinguishable from a nonexistent conversation (US3, FR-007, FR-008) |
| `conversation_id` doesn't exist, or belongs to another user | `404`, identical response either way (FR-008) |
| Empty/whitespace-only `message` | `400`, no row persisted (FR-016) |
| Ambiguous task reference in `message` | `200`, assistant asks a clarifying question instead of acting (FR-009) |
| Referenced task doesn't exist / not owned | `200`, assistant reports "couldn't find that task"; no tool mutates data (FR-008, US4/US5/US6) |
| Transient failure while executing a tool | `500` (or, if recoverable mid-turn, a `200` with a failure explanation in `response`) — never a false "success" confirmation (FR-015) |
| Any unhandled internal error | `500` with a generic, non-leaking message |
