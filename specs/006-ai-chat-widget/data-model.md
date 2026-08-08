# Phase 1 Data Model: AI Assistant Chat Widget

This feature introduces no database schema — its state is transient,
client-side (React) state only, matching spec.md → Key Entities. These
types are defined in `frontend/types/chat-widget.ts`.

## Entity: WidgetMessage

Source: spec.md → Key Entities → Widget Message.

| Field | Type | Required | Constraints | Notes |
|---|---|---|---|---|
| `id` | string | yes (client-generated) | unique within the conversation | Stable React key; ordering key alongside array position |
| `role` | `"user" \| "assistant"` | yes | one of the two values | FR-005 — drives bubble styling |
| `content` | string | yes | non-empty after trimming for `role: "user"` | FR-006, FR-016 |
| `status` | `"sending" \| "sent" \| "error"` | no (defaults to `"sent"`) | only meaningful on the most recent message | Drives the "responding"/failure UI (FR-011, Edge Cases) |
| `createdAt` | string (ISO timestamp) | yes (client-generated) | monotonically increasing within a conversation | Display ordering only — not a persistence guarantee (see note below) |

### Validation rules

- `content` for a `role: "user"` message MUST be non-empty after trimming
  before it is appended to state — enforced by `ChatInput`/`useAskAIWidget`
  before creating the message, not after (FR-006).
- Only one message may be `status: "sending"` at a time; `useAskAIWidget`
  MUST reject (no-op) a new `sendMessage` call while one is already pending
  (FR-012).

### Not a persistence layer

`WidgetMessage` lives only in the `useAskAIWidget` hook's in-memory state
for the current page session (spec.md Assumptions: reopening within the
same visit preserves it; a full reload does not, since that is the
separate `005-ai-chatbot-mcp` capability's concern once wired in). This
type intentionally has no relationship to that feature's persisted
`Message` table (`specs/005-ai-chatbot-mcp/data-model.md`) — when the real
responder is wired in, mapping between the two shapes happens inside the
responder implementation, not by unifying the types.

## Entity: Suggestion

Source: spec.md → Key Entities → Suggestion.

| Field | Type | Required | Constraints | Notes |
|---|---|---|---|---|
| `id` | string | yes | unique | React key |
| `label` | string | yes | short (chip text) | e.g. `"Add a task"` — FR-007 |
| `prompt` | string | yes | the exact message sent on activation | May equal `label` or be phrased slightly differently for the assistant |

The three required suggestions (FR-007) are a fixed, hardcoded array — not
user-configurable or persisted.

## Type: ChatResponder (behavioral contract, not a data entity)

```ts
type ChatResponder = (
  message: string,
  history: WidgetMessage[]
) => Promise<{ content: string }>;
```

This is the swappable seam from research.md R5 / spec.md FR-015. It is
documented in full, alongside its default placeholder implementation and
its future real implementation, in
`contracts/chat-widget-interface.md`.
