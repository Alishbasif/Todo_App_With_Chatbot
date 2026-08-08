# Quickstart: AI-Powered Task Management Chatbot

## Prerequisites

- Everything required by `specs/backendspecs/quickstart.md` (this feature
  builds directly on top of the running Phase II backend)
- A Google API key with access to the Gemini API (research.md R4/R8 —
  used through the OpenAI Agents SDK's OpenAI-compatible client, not
  OpenAI's own API)

**Note**: This implementation pass is backend-only. There is no `/chat`
frontend page yet — verify everything below via `curl`/pytest. The
`006-ai-chat-widget` UI shell and any real frontend wiring to this endpoint
are follow-up work (see plan.md Summary).

## Environment variables

Add to `backend/.env` (never commit this file):

```env
GOOGLE_API_KEY=<your-google-api-key>
GEMINI_MODEL=gemini-2.5-flash
```

`DATABASE_URL` and `BETTER_AUTH_SECRET` are reused unchanged from the
existing backend `.env` (Constitution IV). `GEMINI_MODEL` is optional — the
default above is used if omitted.

**Free-tier quota warning** (found while verifying this feature live):
Google AI Studio free-tier keys have a **per-model daily request quota**,
not just a per-minute one. `gemini-2.0-flash` had a quota of **0/day** for
the key used during development (immediate `429 RESOURCE_EXHAUSTED`) while
`gemini-2.5-flash` had **20/day** — and each chat turn can cost 2+ requests
when the agent calls a tool (one call to decide the tool, another to
produce the final reply). 20/day is enough for a few manual test turns but
will exhaust quickly under real interactive use or repeated smoke testing.
If you hit `429`s, either wait for the daily quota to reset, enable billing
on the Google Cloud project (moves off the free tier), or pick a Gemini
model your key has more headroom on — list them with:
```bash
curl "https://generativelanguage.googleapis.com/v1beta/models?key=$GOOGLE_API_KEY"
```

## Install & run

```bash
cd backend
uv sync                                    # picks up openai-agents + mcp
uv run alembic upgrade head                # applies conversations/messages migration
uv run uvicorn app.main:app --reload --port 8000
```

## Running tests

```bash
cd backend
uv run pytest tests/unit/test_mcp_tools.py       # tool logic, no LLM involved
uv run pytest tests/contract/test_chat_endpoint.py
uv run pytest tests/integration -k chat          # one test per user story (US1–US7)
```

## Verifying the golden path manually

With the backend running, using a valid JWT for `<user_id>`/`<token>` (no
frontend page exists yet in this pass):

1. **Add a task by conversation** (US1):
   ```bash
   curl -X POST http://localhost:8000/api/<user_id>/chat \
     -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
     -d '{"message": "Add a task to buy groceries"}'
   ```
   → confirm `response` mentions "Buy groceries" and `tool_calls` includes
   `add_task`; note the returned `conversation_id`.
2. **View tasks in the same conversation** (US2, US7):
   ```bash
   curl -X POST http://localhost:8000/api/<user_id>/chat \
     -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
     -d '{"conversation_id": <id from step 1>, "message": "What'"'"'s pending?"}'
   ```
   → confirm the reply lists "Buy groceries" as pending.
3. **Mark it complete** (US4):
   ```bash
   curl -X POST http://localhost:8000/api/<user_id>/chat \
     -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
     -d '{"conversation_id": <id>, "message": "I finished the groceries"}'
   ```
   → confirm `response` confirms completion and a follow-up "what have I
   completed?" turn shows it.
4. **Update it** (US5), then **delete it** (US6) similarly, confirming each
   turn's `response` names the affected task and a subsequent "show all my
   tasks" turn reflects the change.
5. **Resume after a restart** (US7): restart the backend process, then send
   another message with the same `conversation_id` → confirm the assistant's
   behavior still reflects the full earlier history (e.g., ask "what did I
   just ask you to do?" and get a coherent answer).
6. **Cross-user isolation** (US3): repeat step 1 as a second test user, then
   as the first user try `{"conversation_id": <second user's id>, ...}` →
   confirm `404`, and confirm neither user's `list_tasks` reply ever
   surfaces the other's tasks.
7. **No credential** (US3): repeat step 1 with no `Authorization` header →
   confirm `401`.
8. **Ambiguous reference** (US6 Scenario 2): create two tasks that both
   mention "meeting", then say "delete the meeting task" → confirm the
   assistant asks which one instead of deleting either.
