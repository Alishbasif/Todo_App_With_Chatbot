---
id: 2
title: AI Chatbot MCP Implementation Plan
stage: plan
date: 2026-08-08
surface: agent
model: claude-sonnet-5
feature: 005-ai-chatbot-mcp
branch: 005-ai-chatbot-mcp
user: Alishba Asif
command: /sp.plan
labels: [phase-3, chatbot, mcp, plan, agents-sdk]
links:
  spec: specs/005-ai-chatbot-mcp/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/005-ai-chatbot-mcp/plan.md
 - specs/005-ai-chatbot-mcp/research.md
 - specs/005-ai-chatbot-mcp/data-model.md
 - specs/005-ai-chatbot-mcp/contracts/chat-api.md
 - specs/005-ai-chatbot-mcp/contracts/mcp-tools.md
 - specs/005-ai-chatbot-mcp/quickstart.md
tests:
 - none (planning stage; no automated tests apply)
---

## Prompt

Create plan.md file for phase-III. Make sure all the requirements are mentioned

## Response snapshot

Ran `.specify/scripts/powershell/setup-plan.ps1 -Json` to scaffold
`specs/005-ai-chatbot-mcp/plan.md`, then produced the full Phase 0/Phase 1
planning artifact set for the `005-ai-chatbot-mcp` spec (all 16 functional
requirements and all 7 user stories from spec.md are traced to specific
plan/contract/data-model sections):

- **plan.md**: Technical Context (Python 3.12+/FastAPI/SQLModel reused,
  `openai-agents` + `mcp` added on the backend, ChatKit + existing
  `lib/api.ts` on the frontend, Neon Postgres + 2 new tables), a full
  Constitution Check table walking Principles I–VI plus the Technology
  Stack and Development Workflow gates (all PASS, no Complexity Tracking
  entries needed), and a concrete Project Structure section listing every
  new/modified file in both `backend/app/` (routes/chat.py,
  services/chat_service.py, mcp/server.py, mcp/tools.py,
  agents/chat_agent.py, repositories/conversation_repository.py, new
  Alembic migration) and `frontend/` (app/(app)/chat/page.tsx,
  components/chat/ChatWindow.tsx, hooks/useChat.ts, types/chat.ts).
  Surfaced one ADR suggestion (not created — awaiting consent): binding the
  authenticated `user_id` server-side into every MCP tool call rather than
  trusting the model's own tool-call argument.
- **research.md**: 8 documented decisions (R1–R8) — ChatKit in
  "custom backend" mode (not OpenAI-hosted threads, to satisfy FR-012–014);
  MCP server reached via a fresh stdio subprocess per turn (not
  network/HTTP, to trivially satisfy statelessness); the `user_id`
  trust-boundary decision (tool schema keeps `user_id` per the hackathon
  spec's documented contract, but the implementation always overrides it
  with the server-bound authenticated identity, never the model's value);
  `openai-agents`/`mcp` package choice (fixed by constitution, no
  alternatives evaluated); full-history-per-turn loading; no 6th
  "find_task" tool — ambiguity is resolved via `list_tasks` + agent
  clarification instead; deterministic automated tests for the tool/service
  layer with a documented manual live-model smoke test for SC-004; new
  `OPENAI_API_KEY` env var.
- **data-model.md**: `Conversation` and `Message` tables exactly matching
  Constitution IV's Phase III schema, with validation rules, a state-
  transition diagram covering the 7-step stateless cycle, the
  read-after-write consistency guarantee, and an explicit note on why
  tool-call transcripts are returned in the API response but not persisted
  as their own row type (not in spec.md's Key Entities).
- **contracts/chat-api.md**: `POST /api/{user_id}/chat` request/response
  shapes, the 7-step behavior contract, and a failure-mode-to-response
  table mirroring the style of the existing `backendspecs/contracts/
  tasks-api.md`.
- **contracts/mcp-tools.md**: all 5 tools (`add_task`, `list_tasks`,
  `complete_task`, `delete_task`, `update_task`) with parameters/returns/
  examples taken directly from the hackathon spec, the trust-boundary rule
  restated up front, and the intent→tool agent-behavior mapping table for
  `chat_agent.py`'s instructions.
- **quickstart.md**: env setup (`OPENAI_API_KEY`), install/run/test
  commands, and an 8-step manual golden-path walkthrough covering every
  user story (US1–US7) plus isolation and ambiguity edge cases.
- Ran `update-agent-context.ps1 -AgentType claude`; it reported updating
  `CLAUDE.md` but the only byte-level change was a stray UTF-8 BOM (this
  repo's `CLAUDE.md` predates the template's marker format, so there was no
  anchor for it to insert an "Active Technologies" section into) — reverted
  that no-op change with `git checkout -- CLAUDE.md` to avoid an
  unintended encoding change.

## Outcome

- ✅ Impact: `005-ai-chatbot-mcp` now has a complete, constitution-checked
  implementation plan ready for `/sp.tasks`; every FR-001–FR-016 and every
  user story US1–US7 from spec.md is traceable to a concrete file, contract
  clause, or data-model rule.
- 🧪 Tests: None run — planning stage. Testing *strategy* is documented in
  research.md R7 and reflected in plan.md's Project Structure (unit tests
  for MCP tools, contract tests for the chat endpoint, integration tests
  per user story).
- 📁 Files: `specs/005-ai-chatbot-mcp/{plan.md, research.md, data-model.md,
  quickstart.md, contracts/chat-api.md, contracts/mcp-tools.md}` (all new),
  this PHR.
- 🔁 Next prompts: Run `/sp.tasks` for `005-ai-chatbot-mcp` to break this
  plan into dependency-ordered, testable tasks. Optionally run `/sp.adr
  mcp-tool-user-id-trust-boundary` first to record the trust-boundary
  decision surfaced above.
- 🧠 Reflection: The single highest-risk design choice in this plan is the
  MCP `user_id` trust boundary (research.md R3) — every other decision is
  either fixed by the constitution or a straightforward extension of
  existing Phase II patterns (routes → services → repositories, JWT
  dependency reuse, Alembic migrations).

## Evaluation notes (flywheel)

- Failure modes observed: `update-agent-context.ps1` is a no-op for this
  repo's CLAUDE.md format (no "Active Technologies" marker present) —
  worth noting for future `/sp.plan` runs so the reported "✓ Updated" isn't
  mistaken for a real content change without diffing first.
- Graders run and results (PASS/FAIL): Constitution Check — PASS (all rows)
  on first pass; no re-check iteration was needed post-design since no
  Phase 1 artifact introduced a new technology or contract shape not
  already anticipated in Technical Context.
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): During `/sp.tasks`, verify each
  generated task cites the specific FR/US it satisfies, the way this plan's
  contracts do, so traceability survives into the task list.
