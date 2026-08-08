# Owned Contract: Chat Widget Interface

**Status**: Owned by this feature — this is the authoritative definition of
the seams `frontend/hooks/useAskAIWidget.ts`,
`frontend/lib/chat-widget-responder.ts`, and `frontend/components/chat/
AskAIWidget.tsx` implement. Unlike `specs/005-ai-chatbot-mcp/contracts/
chat-api.md`, this is not a network/REST contract — it is an in-process
TypeScript interface contract, because this feature makes no network calls
(FR-014). It exists to make FR-015 ("the reply source MUST be swappable
without touching layout/interaction code") a concrete, checkable contract
rather than an aspiration.

## The `ChatResponder` function contract

```ts
export interface WidgetMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  status?: "sending" | "sent" | "error";
  createdAt: string;
}

export type ChatResponder = (
  message: string,
  history: WidgetMessage[]
) => Promise<{ content: string }>;
```

- **Input**: the new user `message` (already validated non-empty) and the
  full prior `history` for the current widget session (oldest first).
- **Output**: a `Promise` resolving to `{ content: string }` — the
  assistant's reply text. Rejecting the promise signals a failure; the hook
  is responsible for turning that into the Edge Cases' "something went
  wrong" UI state, not the responder itself.
- **MUST NOT** throw synchronously, mutate `history`, or perform any UI
  side effect — a `ChatResponder` is pure I/O: text + history in, reply
  text out.

## Consumers

`useAskAIWidget(responder: ChatResponder = defaultResponder)` accepts a
`ChatResponder` (defaulting to `lib/chat-widget-responder.ts`'s
placeholder) and is the **only** place that ever calls it. No component
(`AskAIWidget`, `ChatDrawer`, `ChatHeader`, `MessageList`, `MessageBubble`,
`ChatInput`, `SuggestionChips`) imports or calls a `ChatResponder` directly.

## Implementation 1 (this feature): placeholder responder

`lib/chat-widget-responder.ts` exports a `defaultResponder: ChatResponder`
that resolves after a short simulated delay with a deterministic,
friendly acknowledgment referencing the user's message (e.g., confirming
receipt) — enough to prove the full open → suggest/type → send → bubble →
status-indicator loop end-to-end (FR-014) without calling any API and
without needing authentication, since this feature makes no backend calls.

## Implementation 2 (future, out of scope for this feature): live responder

When `005-ai-chatbot-mcp` is ready to wire in, a second `ChatResponder`
implementation is added (not a change to this contract's shape) that:

1. Calls the centralized API client (`lib/api.ts`, per Constitution II —
   never `fetch` directly from a component or from this responder itself)
   with `POST /api/{user_id}/chat` (`specs/005-ai-chatbot-mcp/contracts/
   chat-api.md`), passing `message` and the active `conversation_id`.
2. Maps that endpoint's `{ conversation_id, response, tool_calls }` shape
   down to this contract's `{ content: string }` — `response` becomes
   `content`; `conversation_id`/`tool_calls` are either dropped or (as a
   follow-up, not required by this feature) surfaced via an extended
   return shape.
3. Is passed into `useAskAIWidget(liveResponder)` at the `AskAIWidget`
   call site in `app/(app)/dashboard/page.tsx` — a one-line change.

No component, hook internals, or drawer/header/bubble/input code changes
when this swap happens — that is what this contract guarantees (FR-015).

## `AskAIWidget` props contract

```ts
export interface AskAIWidgetProps {
  responder?: ChatResponder; // defaults to the placeholder; pass the live one once available
}
```

Zero required props — `<AskAIWidget />` MUST be mountable with no
arguments (as it is today in `app/(app)/dashboard/page.tsx`) and produce
the fully functional placeholder experience described in spec.md.
