---
description: "Task list for AI-Powered Task Management Chatbot (backend)"
---

# Tasks: AI-Powered Task Management Chatbot (Backend)

**Input**: Design documents from `specs/005-ai-chatbot-mcp/` (plan.md, spec.md, data-model.md, contracts/chat-api.md, contracts/mcp-tools.md, research.md, quickstart.md)
**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Scope note**: Per plan.md's Summary/Constitution Check, this implementation
pass is **backend only**. The OpenAI ChatKit frontend page is deferred — see
`006-ai-chat-widget` for the independently-planned UI shell. All tasks below
are under `backend/`.

**Model provider note**: Per research.md R4/R8 (amended for this pass), the
Agent's model is **Google Gemini**, called through Gemini's OpenAI-compatible
endpoint with `GOOGLE_API_KEY` — the OpenAI Agents SDK framework itself is
unchanged.

**Tests**: research.md R7 commits to deterministic, stubbed-model automated
tests (no live LLM calls in CI) — test tasks are included per story below.

**Organization**: Tasks are grouped by user story (spec.md, P1 → P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task includes an exact file path under `backend/`

## Path Conventions

All paths are relative to the repository root and match `plan.md`'s Project
Structure: `backend/app/{core,db,schemas,repositories,mcp,agents,routes}/`,
`backend/alembic/versions/`, `backend/tests/{unit,contract,integration}/`.

## Why most stories are test-heavy, not code-heavy

Unlike the Phase II tasks REST API (5 independent CRUD endpoints, naturally
one-story-per-verb), this feature's mechanism is a **single coherent unit**:
one MCP server registering all 5 tools together, and one agent prompt
covering all 5 behaviors, built once in Foundational. Each user story phase
therefore mainly adds its own integration test proving that specific
behavior end-to-end, plus any behavior that is genuinely specific to that
story (e.g., US3's ownership check, US6's ambiguity-clarification
instructions). This is called out explicitly per phase below rather than
inventing artificial busywork.

---

## Phase 1: Setup

- [X] T001 Add `openai-agents`, `mcp` (Official MCP Python SDK), and `openai` to `backend/pyproject.toml` dependencies (already installed via `uv add`; confirm pins are recorded)
- [X] T002 [P] Add `google_api_key` (required) and `gemini_model` (default `"gemini-2.0-flash"`) settings to `backend/app/core/config.py`, and document `GOOGLE_API_KEY`/`GEMINI_MODEL` in `backend/.env.example` (research.md R8) — `OPENAI_API_KEY` is NOT added
- [X] T003 [P] Create `backend/app/mcp/__init__.py` and `backend/app/agents/__init__.py` package directories

**Checkpoint**: New packages/settings scaffolded

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add `Conversation` and `Message` SQLModel tables to `backend/app/db/models.py` per data-model.md (indexes on `conversations.user_id`, `messages.conversation_id`)
- [X] T005 Generate the Alembic migration for `conversations`/`messages` in `backend/alembic/versions/` (depends on T004)
- [X] T006 [P] Define `ChatRequest` (validates `message` non-empty after trimming) and `ChatResponse` pydantic schemas in `backend/app/schemas/chat.py` per contracts/chat-api.md
- [X] T007 Implement `conversation_repository` — `get_or_create` (scoped to `user_id`, 404-equivalent `None`/raise if `conversation_id` doesn't belong to the user), `list_messages` (ordered), `add_message` — in `backend/app/repositories/conversation_repository.py` (depends on T004)
- [X] T008 [P] Write unit tests for the 5 MCP tools (add/list/complete/delete/update — success shapes, not-found shapes, and that a model-supplied `user_id` argument is ignored in favor of the trusted `CHAT_USER_ID`) in `backend/tests/unit/test_mcp_tools.py`, written against contracts/mcp-tools.md so they fail until T009 — confirmed red (ImportError) before T009
- [X] T009 Implement the 5 MCP tool functions — trusted `user_id` read from the `CHAT_USER_ID` environment variable, never from the LLM-supplied argument (research.md R3) — delegating to `app.repositories.task_repository`, in `backend/app/mcp/tools.py` so T008 passes (depends on T007, T008) — 12/12 passing against the real Neon DB
- [X] T010 Implement the MCP server (Official MCP SDK `FastMCP`, registers the 5 T009 tools, runnable as `python -m app.mcp.server` over stdio) in `backend/app/mcp/server.py` (depends on T009) — smoke-tested live over real stdio via `MCPServerStdio` (~6.5s cold-start incl. first Neon connection; noted in chat_agent.py's timeout setting)
- [X] T011 Implement the Gemini-backed `Agent` builder — base instructions covering all 5 tool mappings, mandatory confirmations, and graceful not-found handling (contracts/mcp-tools.md's Agent Behavior table) — plus the per-turn `MCPServerStdio` factory that binds `CHAT_USER_ID`/`DATABASE_URL` into the subprocess environment, in `backend/app/agents/chat_agent.py` (depends on T002, T010) — verified construction works without a live `GOOGLE_API_KEY`
- [X] T012 [P] Add a monkeypatchable `_run_agent` seam (returns a small `AgentTurnResult(final_output, tool_calls)` dataclass) in `backend/app/services/chat_service.py`'s module, plus a `fake_agent_turn` pytest helper (`FakeAgentTurns`) in `backend/tests/conftest.py`, so contract/integration tests never require a live `GOOGLE_API_KEY` or network call (research.md R7)
- [X] T013 Implement `chat_service.send_message` — the 7-step stateless cycle: validate → get-or-create conversation (404 if `conversation_id` belongs to another user) → load history → persist user message → `_run_agent` → persist assistant message → return result — in `backend/app/services/chat_service.py` per contracts/chat-api.md (depends on T006, T007, T011, T012)
- [X] T014 [P] Write the contract test for `POST /api/{user_id}/chat` (request/response shape, 401, 404 on cross-user `conversation_id`, 400 on empty message) in `backend/tests/contract/test_chat_endpoint.py`, using T012's fake-agent fixture, written so it fails until T015 — confirmed red (404s) before T015
- [X] T015 Implement `POST /api/{user_id}/chat` route (reuses `get_current_user_id`/`verify_path_user_matches_token`) in `backend/app/routes/chat.py` so T014 passes (depends on T013, T014) — 7/7 passing
- [X] T016 Mount `chat_router` in `backend/app/main.py` alongside `tasks_router` (depends on T015)

**Checkpoint**: The full stateless chat mechanism works end-to-end against a stubbed agent — every user story below is now a specific scenario through this same path

---

## Phase 3: User Story 1 - Add a Task Through Conversation (Priority: P1) 🎯 MVP

**Goal**: A chat message expressing intent to add a task creates it and the reply confirms it by name

**Independent Test**: Send `{"message": "Add a task to buy groceries"}`, using a fake-agent turn that calls `add_task`; confirm the task is created and the response names it (spec.md US1)

- [X] T017 [P] [US1] Integration test: add-task flow, including the "extra detail becomes description" scenario, in `backend/tests/integration/test_chat_add_task.py` (US1 Acceptance Scenarios 1–3) — 4/4 passing
- [X] T018 [US1] Confirm/tune the `add_task` confirmation wording in `chat_agent.py`'s instructions so it always names the created task (FR-010) (depends on T011) — already covered by the base instructions' universal confirmation rule

**Checkpoint**: User Story 1 independently functional

---

## Phase 4: User Story 2 - View My Tasks Through Conversation (Priority: P1)

**Goal**: A chat message asking to see tasks (all/pending/completed) lists exactly the matching tasks, or says clearly there are none

**Independent Test**: With a mix of pending/completed tasks, send "what's pending?"/"what have I completed?" via fake-agent turns simulating `list_tasks` calls; confirm correct filtering (spec.md US2)

- [X] T019 [P] [US2] Integration test: list-tasks flow (all/pending/completed filters, empty-list wording) in `backend/tests/integration/test_chat_view_tasks.py` (US2 Acceptance Scenarios 1–3) — 4/4 passing
- [X] T020 [US2] Confirm/tune the `list_tasks` empty-result wording ("no tasks yet") in `chat_agent.py`'s instructions (FR-002) (depends on T011) — added explicit empty-list guidance

**Checkpoint**: User Stories 1–2 independently functional

---

## Phase 5: User Story 3 - Chatbot Only Ever Acts on My Own Tasks (Priority: P1)

**Goal**: Cross-user access to tasks or conversations is impossible, and missing/invalid credentials are rejected before any data is touched

**Independent Test**: Two users' tasks/conversations never cross; a `conversation_id` belonging to another user returns 404; no-credential requests return 401 (spec.md US3)

- [X] T021 [P] [US3] Integration test: cross-user isolation for chat (User A cannot list/act on User B's tasks via chat; User A's `conversation_id` reference to User B's conversation is refused; no-credential request is rejected) in `backend/tests/integration/test_chat_isolation.py` (US3 Acceptance Scenarios 1–3) — 4/4 passing
- [X] T022 [US3] Add the explicit ownership check to `conversation_repository.get_or_create` — a `conversation_id` that exists but belongs to a different `user_id` MUST be treated identically to a nonexistent one (404) (FR-008) (depends on T007) — implemented as part of T007; verified by T021

**Checkpoint**: User Stories 1–3 (all P1) independently functional — this is the P1 MVP

---

## Phase 6: User Story 4 - Mark a Task Complete Through Conversation (Priority: P2)

**Goal**: "Mark task N complete" / "I finished X" marks the task complete idempotently, or reports it wasn't found

**Independent Test**: Complete an incomplete task via chat, confirm the reply names it and a follow-up "what have I completed" shows it (spec.md US4)

- [X] T023 [P] [US4] Integration test: complete-task flow, including the not-found case and idempotency (completing an already-complete task doesn't error) in `backend/tests/integration/test_chat_complete_task.py` (US4 Acceptance Scenarios 1–2) — 3/3 passing (idempotency covered at the tool layer in T009/test_mcp_tools.py)
- [X] T024 [US4] Confirm/tune the `complete_task` not-found wording in `chat_agent.py`'s instructions (FR-008) (depends on T011) — already covered by the base instructions' not-found rule

**Checkpoint**: User Stories 1–4 independently functional

---

## Phase 7: User Story 5 - Update a Task Through Conversation (Priority: P2)

**Goal**: "Change task N to 'X'" updates the title/description, or reports it wasn't found

**Independent Test**: Update an existing task's title via chat, confirm the reply names the new title and a follow-up listing reflects it (spec.md US5)

- [X] T025 [P] [US5] Integration test: update-task flow, including the not-found case, in `backend/tests/integration/test_chat_update_task.py` (US5 Acceptance Scenarios 1–2) — 2/2 passing
- [X] T026 [US5] Confirm/tune the `update_task` confirmation wording (names the new title) in `chat_agent.py`'s instructions (FR-010) (depends on T011) — already covered by the base instructions' universal confirmation rule

**Checkpoint**: User Stories 1–5 independently functional

---

## Phase 8: User Story 7 - Carry Context Across a Conversation (Priority: P2)

**Goal**: Later turns in the same conversation use earlier context; a conversation is resumable using only persisted data after a simulated restart; a fresh conversation starts empty

**Independent Test**: Exchange several fake-agent turns in one conversation, confirm each turn's agent input includes prior history; simulate "restart" by calling `send_message` again with no shared process state and confirm history still loads from the database (spec.md US7)

- [X] T027 [P] [US7] Integration test: multi-turn history is passed to `_run_agent` on later turns, resume-after-restart uses only DB-persisted data, and a new conversation starts with empty history, in `backend/tests/integration/test_chat_conversation_context.py` (US7 Acceptance Scenarios 1–3) — 3/3 passing
- [X] T028 [US7] Audit `chat_service.py`/`app/mcp/server.py`/`app/agents/chat_agent.py` for any module-level or process-lifetime mutable state that could leak between requests or conversations; confirm none exists (FR-014) (depends on T013) — audited: only immutable module-level constants/singleton exception objects exist; the MCP subprocess itself is fresh per turn (research.md R2), so even its module-level `mcp` object never survives across turns

**Checkpoint**: User Stories 1–5 and 7 (all but US6) independently functional

---

## Phase 9: User Story 6 - Delete a Task Through Conversation (Priority: P3)

**Goal**: "Delete task N" / "delete the meeting task" removes the task, asking for clarification first if a description could match more than one task

**Independent Test**: Delete by number (works), delete by ambiguous description with two matching tasks (assistant asks first, per a fake-agent turn simulating that decision), delete a not-found task (spec.md US6)

- [X] T029 [P] [US6] Integration test: delete-task flow by number, the not-found case, and the ambiguous-description case (fake-agent turn returns a clarifying question with no tool call, and no task is deleted) in `backend/tests/integration/test_chat_delete_task.py` (US6 Acceptance Scenarios 1–3) — 3/3 passing
- [X] T030 [US6] Add the ambiguous-reference clarification behavior ("call `list_tasks` first when referenced by description; ask which one if more than one could match; never guess") to `chat_agent.py`'s instructions (FR-009) (depends on T011) — already covered by the base instructions' "Identifying which task the user means" section

**Checkpoint**: All 7 user stories independently functional and working together

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T031 [P] Verify no `OPENAI_API_KEY` reference exists anywhere in `backend/` (grep check) and `backend/.env.example` documents only `GOOGLE_API_KEY`/`GEMINI_MODEL` for this feature — confirmed zero matches
- [X] T032 [P] Verify all 5 MCP tool return shapes match contracts/mcp-tools.md's example outputs exactly (field names and types) — asserted exact-equality in `test_mcp_tools.py`, all passing
- [X] T033 Run the quickstart.md manual golden-path validation end-to-end against a real `GOOGLE_API_KEY` — **PARTIALLY RUN, real success confirmed**: the user supplied a real Gemini key. Verified directly against the OpenAI Agents SDK (`Runner.run` → "PONG") and then through the full stack (`POST /api/{user_id}/chat` → real MCP subprocess → real Gemini → real Neon DB): "add a task to buy groceries" and two more add-task turns all succeeded end-to-end, confirmed by rows actually appearing in `tasks`/`conversations`/`messages` (cleaned up afterward). The remaining golden-path steps could not run in the same session because the API key's **free-tier quota is 20 requests/day per model** (`gemini-2.0-flash`: quota 0/day — unusable; switched default to `gemini-2.5-flash`: quota 20/day) — a Google Cloud account/billing constraint, not a defect in this implementation. Documented in quickstart.md; re-run the remaining steps once quota resets or billing is enabled.
- [X] T034 [P] Code cleanup: remove dead code/unused imports across `backend/app/mcp/`, `backend/app/agents/`, `backend/app/services/chat_service.py` — `ruff check app tests` passes clean

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories; builds the entire mechanism (DB tables, MCP tools/server, agent, chat service, endpoint) behind a stubbed-model seam
- **User Stories (Phase 3–9)**: All depend on Foundational; implement in priority order (US1, US2, US3 → US4, US5, US7 → US6) since each adds its integration test plus any story-specific hardening
- **Polish (Phase 10)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1, US2, US3 (P1)**: Each depends only on Foundational (Phase 2) — together they are the P1 MVP
- **US4, US5, US7 (P2)**: Each depends only on Foundational (Phase 2); independent of each other
- **US6 (P3)**: Depends only on Foundational (Phase 2)

### Parallel Opportunities

- T002, T003 (Setup) can run in parallel
- T006, T008 (Foundational, different files, no incomplete dependency) can run in parallel
- T012, T014 are marked [P] where they have no incomplete-task dependency
- Every story's test task (T017, T019, T021, T023, T025, T027, T029) can run in parallel with each other once Foundational is done, since each targets its own new test file
- T031, T032, T034 (Polish) can run in parallel

---

## Implementation Strategy

### MVP First (User Stories 1 + 2 + 3)

1. Setup → Foundational (the whole mechanism, stubbed-model tested)
2. US1 (Add) → US2 (View) → US3 (Isolation)
3. **STOP and VALIDATE**: `uv run pytest tests/integration -k "add_task or view_tasks or isolation"`
4. This is the P1 MVP

### Incremental Delivery

1. Setup + Foundational → mechanism ready, contract-tested
2. US1 → US2 → US3 → MVP demo
3. US4 → US5 → US7 → full P2 coverage
4. US6 → full spec coverage
5. Polish → manual live-Gemini smoke test (quickstart.md), cleanup

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- Every task maps to a specific FR-/SC-/US- ID from spec.md or a decision from plan.md/research.md/contracts
- This pass is backend-only; the frontend/ChatKit half of Constitution Principle V is deferred (plan.md Constitution Check)
- Automated tests never call a live LLM (research.md R7); T033 is the one manual, live-model verification step
- Commit after each task or logical group; stop at any checkpoint to validate a story independently
