# Phase 1 Data Model: AI-Powered Task Management Chatbot

Authoritative schema for this feature's new persisted data, per spec.md →
Key Entities and Constitution IV. `tasks` is referenced but owned by the
`backendspecs` feature (see `specs/backendspecs/data-model.md`); this
feature does not redefine it.

## Entity: Conversation

Source: spec.md → Key Entities → Conversation; Constitution IV.

| Field | Type | Required | Constraints | Notes |
|---|---|---|---|---|
| `id` | integer | yes (server-assigned) | primary key, auto-increment | FR-012 |
| `user_id` | string | yes | foreign key → `users.id`, indexed | Owner; every query MUST filter on this (FR-007) |
| `created_at` | timestamp | yes (server-assigned) | set once on creation | FR-012 |
| `updated_at` | timestamp | yes (server-assigned) | refreshed on every new message | FR-013 |

### Indexes

- `conversations.user_id` — every list/resume operation filters by this
  column (Constitution IV, FR-007).

### Validation rules

- `user_id` is never accepted from a request body — it is always derived
  from the verified JWT identity (FR-007), never from client input or
  conversation content.
- A conversation belongs to exactly one user for its entire lifetime; it is
  never reassigned (spec.md Assumptions: no cross-user shared
  conversations).

## Entity: Message

Source: spec.md → Key Entities → Message; Constitution IV.

| Field | Type | Required | Constraints | Notes |
|---|---|---|---|---|
| `id` | integer | yes (server-assigned) | primary key, auto-increment | FR-012 |
| `conversation_id` | integer | yes | foreign key → `conversations.id`, indexed | Groups messages into one conversation |
| `user_id` | string | yes | foreign key → `users.id` | Denormalized owner check — MUST match the parent conversation's `user_id` (defense in depth for FR-007) |
| `role` | string | yes | one of `"user"`, `"assistant"` | FR-012; no `"tool"`/`"system"` rows are persisted (see Consistency guarantee below) |
| `content` | text | yes | non-empty after trimming (FR-016 rejects empty/whitespace-only *user* messages before a `Message` row is ever created for them) | FR-012 |
| `created_at` | timestamp | yes (server-assigned) | set once on creation, defines turn order | FR-012, US7 |

### Indexes

- `messages.conversation_id` — every history-load operation filters and
  orders by this column (FR-012, R5 in research.md).

### Validation rules

- `role` MUST be exactly `"user"` or `"assistant"` — never derived from
  client input beyond selecting which side of the exchange a row
  represents; the API layer sets it, not the request body.
- `content` for a `"user"` row MUST be non-empty after trimming; the chat
  service rejects an empty/whitespace-only incoming message before writing
  any row (FR-016) — no empty `Message` row is ever persisted for a
  rejected input.
- `conversation_id` MUST reference a conversation owned by the same
  `user_id` making the request; a mismatch is treated as "not found"
  (FR-008), identical to the existing task not-found handling.

### State transitions

```text
[conversation created] --user sends message (FR-012)--> user Message row persisted, conversation.updated_at refreshed
user Message persisted --agent runs (Constitution VI 7-step cycle)--> zero or more MCP tool calls (not persisted as rows) --> assistant Message row persisted, conversation.updated_at refreshed
[conversation exists] --service restart + new message on same conversation_id (FR-013)--> history reloaded from these two tables, cycle continues unchanged
[user starts fresh] --no conversation_id supplied--> new Conversation row created, independent of prior ones (US7 Scenario 3)
```

### Consistency guarantee

Every persisted user/assistant message pair MUST be visible to the very
next request against the same `conversation_id` (read-after-write
consistency) — this is what makes FR-013 resumability correct. No caching
layer sits between the chat endpoint and the database for this feature,
matching the equivalent guarantee already established for `tasks`
(backendspecs data-model.md).

### Why tool-call transcripts are not a persisted row type

The chat API's response includes a `tool_calls` list for the *current* turn
(per contracts/chat-api.md), but individual tool invocations are not
persisted as their own `Message` rows or a separate table. Spec.md's Key
Entities section defines only `Task`, `Conversation`, and `Message`
(user/assistant roles) as data this feature must persist; no user story or
functional requirement calls for querying past tool-call history
independently of the assistant's confirmation text that already describes
the outcome (FR-010). Keeping the schema to exactly what Constitution IV
specifies avoids introducing an undocumented data contract.

## Entity: Task (referenced only — not owned by this feature)

- Owned by `backendspecs` (see `specs/backendspecs/data-model.md`): `id`,
  `user_id`, `title`, `description`, `completed`, `created_at`,
  `updated_at`.
- This feature's MCP tools read and write `Task` rows through the existing
  `app.repositories.task_repository` module — it does not duplicate or
  bypass that repository's validation rules (title 1–200 chars, description
  ≤1000 chars, `user_id` never client-supplied).

## Entity: User (referenced only — not owned by this feature)

- Managed by Better Auth; schema owned by the Database & Authentication
  feature (`id`, `email`, `name`, `created_at` — Constitution IV). This
  feature only consumes a `user_id` string extracted from a verified JWT.
