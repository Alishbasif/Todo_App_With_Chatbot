# Implementation Plan: AI-Powered Task Management Chatbot

**Branch**: `005-ai-chatbot-mcp` | **Date**: 2026-08-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/005-ai-chatbot-mcp/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Add a conversational way to manage the existing Phase II task list: an
authenticated user chats in natural language ("add a task to buy
groceries", "what's pending?", "mark task 3 done") and the assistant
performs the same five task operations already defined for Phase II
(add/list/complete/update/delete), scoped strictly to that user. Technical
approach: a stateless `POST /api/{user_id}/chat` FastAPI endpoint persists
every turn to two new tables (`conversations`, `messages`), then runs an
OpenAI Agents SDK agent whose only means of touching task data is a set of
exactly five tools exposed by an Official-MCP-SDK tool server
(`add_task`, `list_tasks`, `complete_task`, `delete_task`, `update_task`).
The authenticated `user_id` is bound server-side into every tool call — it
is never trusted from model output — so the isolation guarantee from
Constitution III/Principle VI holds even if the model misbehaves.

**Implementation-pass update**: per explicit direction, the `Agent`'s model
is Google Gemini, called through Gemini's OpenAI-compatible endpoint with a
`GOOGLE_API_KEY` — the OpenAI Agents SDK itself (the framework Constitution
V/VI names) is unchanged; see research.md R4/R8. This implementation pass
covers the **backend only** (database, MCP server, Agents SDK wiring, chat
endpoint, and its tests) — the OpenAI ChatKit frontend page is deferred:
`006-ai-chat-widget` already ships an independent, themed chat UI shell
against a placeholder responder, and wiring either that shell or a real
ChatKit page to this backend's `POST /api/{user_id}/chat` endpoint is a
follow-up, not part of these tasks.

## Technical Context

**Language/Version**: Python 3.12+ (backend, matches `backend/pyproject.toml`); TypeScript 5 / Node 20+ (frontend, matches existing `frontend/package.json`)
**Primary Dependencies**: FastAPI, SQLModel, PyJWT (all existing/reused) + `openai-agents` (OpenAI Agents SDK) + `mcp` (Official MCP Python SDK) + `openai` (the `AsyncOpenAI` client, pointed at Google Gemini's OpenAI-compatible endpoint — research.md R4) on the backend. The OpenAI ChatKit frontend page is deferred (see Summary) — no frontend dependency changes in this implementation pass
**Storage**: Neon Serverless PostgreSQL via SQLModel (existing) — adds two tables, `conversations` and `messages`, via a new Alembic migration
**Testing**: pytest + httpx (backend `tests/unit`, `tests/contract`, `tests/integration` — existing layout); Vitest (frontend `tests/unit`) + Playwright (frontend `tests/e2e` — existing layout)
**Target Platform**: Linux server (Uvicorn; containerized in Phase IV/V) + modern browsers (existing Next.js deployment target)
**Project Type**: Web — monorepo with `backend/` + `frontend/` (existing Option 2 structure; extended, not changed)
**Performance Goals**: A single-tool-call chat turn returns to the user within ~5s p95 end-to-end (dominated by the underlying model call, which this feature does not control); the MCP tool's own database read/write completes within 200ms p95, matching the existing tasks API (backendspecs SC-003)
**Constraints**: The chat endpoint and every MCP tool call MUST be stateless — no per-conversation data may be held in server process memory between requests (Constitution VI, FR-014); every MCP tool call MUST be scoped to the authenticated user's own `user_id`, injected server-side and never trusted from model/tool-call output (Constitution VI, FR-007, FR-008); no hardcoded secrets — `GOOGLE_API_KEY` (not `OPENAI_API_KEY` — research.md R8) joins the existing `DATABASE_URL`/`BETTER_AUTH_SECRET` environment variables
**Scale/Scope**: Hackathon-scale, single-region deployment; exactly 5 MCP tools (no more, no fewer — Constitution VI); 1 new REST endpoint; 2 new database tables; no new frontend page in this pass (deferred — see Summary); no multi-tenant/org concepts beyond the existing per-user isolation model

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Gate | Requirement | Status |
|---|---|---|
| I. Spec-Driven Development | Feature has `specs/005-ai-chatbot-mcp/spec.md`; this plan and its PHR are recorded under `history/prompts/005-ai-chatbot-mcp/`; no application code is hand-written outside the Claude-Code-generated flow | PASS |
| II. Frontend (Next.js App Router) | No frontend page is built in this implementation pass (deferred — see Summary); `006-ai-chat-widget` already provides an independently-planned, themed UI shell that a future pass wires to this backend | N/A (deferred, not violated) |
| III. Backend (FastAPI, user isolation) | New `POST /api/{user_id}/chat` reuses the existing `get_current_user_id`/`verify_path_user_matches_token` dependencies (`app/core/security.py`) — same 401/404 isolation semantics as the tasks API; routes → services → repositories layering preserved | PASS |
| IV. Database & Auth (Neon + SQLModel + Better Auth/JWT) | `conversations`/`messages` tables match the Constitution IV schema exactly; ships as one new Alembic migration; `BETTER_AUTH_SECRET` reused unchanged, no new auth mechanism introduced | PASS |
| V. Conversational AI Interface (ChatKit + Agents SDK) | Backend AI logic uses OpenAI Agents SDK (Agent + Runner), per research.md R4 configured against Google Gemini's OpenAI-compatible endpoint rather than OpenAI's own API; the agent touches task data only through the Principle VI tools; confirmations and graceful errors are contract requirements (see contracts/chat-api.md). The ChatKit **frontend** half of this principle is deferred to a follow-up pass (see II above) | PASS (backend half); frontend half deferred, not violated |
| VI. MCP Tool Server & Stateless Chat Architecture | Exactly the 5 named tools, implemented with the Official MCP SDK; chat endpoint follows the mandated 7-step stateless cycle; per-user scoping enforced server-side inside the tool layer (see research.md decision on trust boundary) | PASS |
| Technology Stack (fixed) | No framework/ORM/DB/auth substitution; the Agents SDK/MCP SDK are used exactly as named — only the model *provider* behind the SDK's client changed (Gemini via `GOOGLE_API_KEY`, research.md R4), which the stack table does not pin down | PASS |
| Dev Workflow — spec→plan→tasks→implement order | This plan follows an approved `spec.md`; `/sp.tasks` is being run now, immediately followed by `/sp.implement` in the same pass | PASS (in progress) |
| Dev Workflow — no hardcoded secrets | `GOOGLE_API_KEY` added to `.env.example`, never literal in source (research.md R8) | PASS (planned) |
| Dev Workflow — smallest viable diff | Plan extends only `backend/app/`; no frontend or unrelated refactors in this pass | PASS |

No violations identified. Complexity Tracking is not needed for this plan.

> 📋 **Architectural decision detected**: binding the authenticated `user_id`
> server-side into every MCP tool call — and having the tool implementation
> ignore/override any `user_id` value the model itself supplies — is a
> security-significant, hard-to-reverse choice (it's the only thing standing
> between "the agent hallucinates a `user_id`" and a cross-user data leak).
> Document reasoning and tradeoffs? Run `/sp.adr mcp-tool-user-id-trust-boundary`.
> (Not created — awaiting your consent.)

## Project Structure

### Documentation (this feature)

```text
specs/005-ai-chatbot-mcp/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
│   ├── chat-api.md
│   └── mcp-tools.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── main.py                          # [MODIFY] mount chat_router alongside tasks_router
│   ├── core/
│   │   ├── config.py                    # [MODIFY] add GOOGLE_API_KEY, GEMINI_MODEL, chat/MCP settings
│   │   └── security.py                  # [REUSE] get_current_user_id, verify_path_user_matches_token
│   ├── db/
│   │   └── models.py                    # [MODIFY] add Conversation, Message SQLModel tables
│   ├── schemas/
│   │   └── chat.py                      # [NEW] ChatRequest / ChatResponse pydantic models
│   ├── repositories/
│   │   └── conversation_repository.py   # [NEW] conversation/message persistence
│   ├── services/
│   │   └── chat_service.py              # [NEW] 7-step stateless chat cycle orchestration
│   ├── mcp/
│   │   ├── server.py                    # [NEW] Official MCP SDK server, registers the 5 tools
│   │   └── tools.py                     # [NEW] add_task/list_tasks/complete_task/delete_task/update_task implementations (call task_repository, trusted user_id only)
│   ├── agents/
│   │   └── chat_agent.py                # [NEW] OpenAI Agents SDK Agent definition, instructions, MCP server wiring
│   └── routes/
│       └── chat.py                      # [NEW] POST /api/{user_id}/chat
├── alembic/versions/
│   └── <new>_add_conversations_messages.py   # [NEW] migration
└── tests/
    ├── contract/
    │   └── test_chat_endpoint.py        # [NEW] request/response shape, auth, isolation
    ├── integration/
    │   ├── test_chat_add_task.py        # [NEW] US1
    │   ├── test_chat_view_tasks.py      # [NEW] US2
    │   ├── test_chat_isolation.py       # [NEW] US3
    │   ├── test_chat_complete_task.py   # [NEW] US4
    │   ├── test_chat_update_task.py     # [NEW] US5
    │   ├── test_chat_delete_task.py     # [NEW] US6
    │   └── test_chat_conversation_context.py  # [NEW] US7 (multi-turn + resume)
    └── unit/
        └── test_mcp_tools.py            # [NEW] each MCP tool function in isolation, no LLM involved

```

**Frontend (`frontend/app/(app)/chat/`, `components/chat/ChatWindow.tsx`,
`hooks/useChat.ts`, `types/chat.ts`) is explicitly deferred** — not built in
this implementation pass. See Summary/Constitution Check: `006-ai-chat-widget`
already delivers an independently-planned chat UI shell; wiring a frontend
(that shell, a real ChatKit page, or both) to this backend's
`POST /api/{user_id}/chat` is a follow-up piece of work, not part of this
feature's tasks.

**Structure Decision**: Extend the existing monorepo (`backend/` + `frontend/`)
rather than introducing a third service. The MCP tool server and the OpenAI
Agents SDK agent live inside `backend/app/` as new `mcp/` and `agents/`
packages — not a separately deployed service — because Constitution VI's
statelessness requirement is satisfied either way, and a single deployable
backend keeps Phase IV/V containerization (one backend image) simple. The
MCP server is connected to over `stdio` as a short-lived subprocess per chat
request/turn (see research.md), not over the network, so no new port or
service needs to be exposed. This implementation pass builds the `backend/`
tree only.

## Complexity Tracking

*No entries — Constitution Check has no violations to justify.*
