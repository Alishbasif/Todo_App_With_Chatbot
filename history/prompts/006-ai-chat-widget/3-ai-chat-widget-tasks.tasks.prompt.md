---
id: 3
title: AI Chat Widget Tasks Breakdown
stage: tasks
date: 2026-08-08
surface: agent
model: claude-sonnet-5
feature: 006-ai-chat-widget
branch: 006-ai-chat-widget
user: Alishba Asif
command: /sp.tasks
labels: [phase-3, chatbot, ui, frontend, tasks]
links:
  spec: specs/006-ai-chat-widget/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/006-ai-chat-widget/tasks.md
tests:
 - none (task-breakdown stage; tasks themselves define future test tasks)
---

## Prompt

Now create tasks.md file use plan.md if needed

## Response snapshot

Ran `.specify/scripts/powershell/check-prerequisites.ps1 -Json`, confirming
`FEATURE_DIR=specs/006-ai-chat-widget` with `research.md`, `data-model.md`,
`contracts/`, and `quickstart.md` all available. Reviewed
`specs/frontendspecs/tasks.md` first to match this repo's established
tasks.md conventions (per-story Tests-before-Implementation subsections,
`[P]` only when a task has zero dependency annotation, a Dependencies &
Execution Order section, Parallel Example, and Implementation Strategy),
then generated `specs/006-ai-chat-widget/tasks.md` from `plan.md`'s Project
Structure and `spec.md`'s 5 user stories.

Structure: **35 tasks** (T001–T035) across 8 phases:
- **Phase 1 Setup** (T001–T002): chat component directory, new Tailwind
  slide-in/out keyframes (research.md R3).
- **Phase 2 Foundational** (T003–T006): `WidgetMessage`/`Suggestion`/
  `ChatResponder` types → `defaultResponder` placeholder → unit tests for
  `useAskAIWidget` (written first, expected to fail) → the hook itself.
  Sequenced test-before-implementation even at the foundational level since
  the hook's ordering/validation/blocking rules (FR-006, FR-012, FR-016)
  are fully unit-testable before any UI exists.
- **Phase 3 US1 — Discover/Open** (T007–T012, 🎯 MVP): e2e test, then
  `AskAIButton`/`ChatHeader` (parallel), `ChatDrawer` (portal + focus trap
  mirroring `Dialog.tsx` + new keyframes), `AskAIWidget` composition,
  mounting in `dashboard/page.tsx` — explicitly not touching
  `TaskDashboard.tsx`.
- **Phase 4 US2 — Suggestion Chips** (T013–T018): pulled `MessageBubble`
  creation forward into this story (not US3) since US2's own acceptance
  criteria require seeing the chip-sent message rendered as a bubble.
- **Phase 5 US3 — Compose/Send/Exchange** (T019–T023): `ChatInput`, wiring,
  status-dot driven by hook state, and inline error rendering for the
  "assistant fails to reply" edge case.
- **Phase 6 US4 — Close Without Disturbing** (T024–T026): mostly a
  verification task (state lifted to `AskAIWidget`, not `ChatDrawer`, so
  close/reopen never touches conversation state or the dashboard) plus one
  additive feature (click-outside-to-close, the spec's "MAY" clause).
- **Phase 7 US5 — Responsive/Polished** (T027–T030): responsive drawer
  width, independent-scroll confirmation, and a full theme-token audit.
- **Phase 8 Polish** (T031–T035): keyboard/reduced-motion accessibility,
  quickstart.md validation, an explicit check that FR-015's responder-swap
  contract holds, dead-code cleanup.

Every task traces to a specific FR-/SC-/US- ID from spec.md or a decision
from plan.md/research.md/contracts — none were invented without a source.
The single shared `frontend/tests/e2e/ask-ai-widget.spec.ts` file (as
scoped in plan.md) is extended incrementally by one task per story rather
than rewritten, each explicitly depending on the prior story's e2e task
since they share a file. `[P]` markers were applied only to tasks with zero
dependency annotation, matching `frontendspecs/tasks.md`'s established
convention exactly.

## Outcome

- ✅ Impact: `006-ai-chat-widget` has a complete, dependency-ordered,
  immediately-executable task list ready for `/sp.implement`. All 16 FRs
  and all 5 user stories are covered; the MVP (US1+US2+US3, all P1) is
  clearly marked and reachable in 23 tasks (T001–T023).
- 🧪 Tests: None run — this is the task-breakdown stage. Test *tasks*
  (T005, T007, T013, T014, T019, T024, T027) are defined and sequenced
  before their corresponding implementation tasks throughout.
- 📁 Files: `specs/006-ai-chat-widget/tasks.md` (new), this PHR.
- 🔁 Next prompts: Run `/sp.implement` for `006-ai-chat-widget`, or
  `/sp.analyze` first for a cross-artifact consistency pass across spec.md/
  plan.md/tasks.md before implementing.
- 🧠 Reflection: The trickiest sequencing call was where `MessageBubble`
  belongs — spec.md's US2 acceptance scenario requires seeing a
  chip-triggered message rendered, so bubble rendering had to be pulled
  forward into US2 rather than left in US3 as the "obvious" story-per-
  component mapping would suggest; this mirrors the same kind of
  cross-story observability dependency `frontendspecs/tasks.md` already
  documented between its own US1 and US2.

## Evaluation notes (flywheel)

- Failure modes observed: none.
- Graders run and results (PASS/FAIL): N/A — no automated grader for
  tasks.md; manual format validation confirmed every task follows
  `- [ ] T### [P?] [Story?] Description with file path` with no
  exceptions.
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): During `/sp.implement`,
  confirm T005's unit tests actually fail before T006 lands (true
  red-green), and that T007/T013/T014/T019/T024/T027's e2e assertions are
  written against `spec.md`'s exact acceptance-scenario wording before the
  corresponding implementation tasks run.
