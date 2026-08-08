---
description: "Task list for AI Assistant Chat Widget (Floating Ask AI Drawer)"
---

# Tasks: AI Assistant Chat Widget (Floating Ask AI Drawer)

**Input**: Design documents from `specs/006-ai-chat-widget/` (plan.md, spec.md, data-model.md, contracts/chat-widget-interface.md, research.md, quickstart.md)
**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: `plan.md`'s Project Structure and `research.md` (R8) explicitly commit
to Vitest + Testing Library and Playwright as this feature's testing stack
(matching the existing `frontend/tests/{unit,e2e}` layout), so test tasks are
included per story below.

**Organization**: Tasks are grouped by user story (from spec.md, P1 → P2) to
enable independent implementation and testing of each story. This is a
frontend-only feature — no backend files are touched (plan.md Technical
Context) and no new npm dependencies are introduced (research.md R1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an
  incomplete task)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Every task includes an exact file path under `frontend/`

## Path Conventions

All paths are relative to the repository root and match `plan.md`'s Project
Structure: `frontend/app/(app)/dashboard/`, `frontend/components/chat/`,
`frontend/hooks/`, `frontend/lib/`, `frontend/types/`,
`frontend/tests/unit/`, `frontend/tests/e2e/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the (already-existing) frontend project for the new chat widget files

- [ ] T001 Create the `frontend/components/chat/` directory for this feature's new components per plan.md's Project Structure
- [ ] T002 [P] Add `drawer-slide-in`/`drawer-slide-out` keyframes and matching `animation` entries to `frontend/tailwind.config.ts`, following the existing `aurora-float`/`fade-up`/`fade-in` pattern (research.md R3)

**Checkpoint**: New-file location ready; the slide-in animation primitive the drawer needs is available

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The shared conversation-state/logic layer that every user story's UI is built on top of

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 Define `WidgetMessage`, `Suggestion`, and `ChatResponder` types in `frontend/types/chat-widget.ts` per data-model.md and contracts/chat-widget-interface.md
- [ ] T004 Implement the default placeholder `defaultResponder: ChatResponder` (resolves with a deterministic, friendly acknowledgment; makes no network call) in `frontend/lib/chat-widget-responder.ts` per contracts/chat-widget-interface.md and research.md R5 (depends on T003)
- [ ] T005 Write unit tests for `useAskAIWidget` — message ordering, empty/whitespace-only input rejected (FR-006), a new send blocked while one is pending (FR-012), and prior messages surviving a remount/reopen (FR-016) — in `frontend/tests/unit/useAskAIWidget.test.ts`, written against the hook's intended contract so they fail until T006 (depends on T003, T004)
- [ ] T006 Implement `useAskAIWidget` hook (owns the `WidgetMessage[]` list and pending/error status, exposes `sendMessage(text)`, accepts an injectable `ChatResponder` defaulting to `defaultResponder`) in `frontend/hooks/useAskAIWidget.ts` so that T005 passes (depends on T003, T004, T005)

**Checkpoint**: State/logic layer built and verified in isolation — UI work for any user story can now begin

---

## Phase 3: User Story 1 - Discover and Open the Assistant (Priority: P1) 🎯 MVP

**Goal**: A floating "Ask AI" control is visible on the dashboard; activating it opens a themed, right-anchored glass drawer with a smooth slide-in animation and a header (title, status indicator, close control)

**Independent Test**: Load `/dashboard`, confirm the floating control is visible and doesn't overlap dashboard UI; activate it and confirm a themed panel slides in from the right showing the "Ask AI" header, a status dot, and a close control (spec.md US1)

### Tests for User Story 1

- [ ] T007 [P] [US1] Playwright e2e test: floating control is visible on the dashboard and doesn't overlap existing controls; activating it opens a drawer with a smooth slide-in and a header showing "Ask AI", a status dot, and a close control, in `frontend/tests/e2e/ask-ai-widget.spec.ts` (US1 Acceptance Scenarios 1–3)

### Implementation for User Story 1

- [ ] T008 [P] [US1] Create `AskAIButton` component (fixed floating control, inline sparkle SVG icon, "Ask AI" label, cyan/emerald accent styling) in `frontend/components/chat/AskAIButton.tsx` (FR-001)
- [ ] T009 [P] [US1] Create `ChatHeader` component ("Ask AI" title, a status dot, a close control) in `frontend/components/chat/ChatHeader.tsx` (FR-004)
- [ ] T010 [US1] Create `ChatDrawer` component — portal-to-`document.body`, right-anchored panel using the existing `glass-panel`/`glass-surface` classes, slide-in/out via T002's keyframes, `role="dialog"` + `aria-modal`, Escape-to-close, and a focus trap mirroring `frontend/components/ui/Dialog.tsx` — in `frontend/components/chat/ChatDrawer.tsx` (FR-002, FR-003) (depends on T002)
- [ ] T011 [US1] Create `AskAIWidget` top-level composition — owns the open/closed boolean, calls `useAskAIWidget()`, renders `AskAIButton` and `ChatDrawer` with `ChatHeader` inside — in `frontend/components/chat/AskAIWidget.tsx` (depends on T006, T008, T009, T010)
- [ ] T012 [US1] Mount `<AskAIWidget />` as a sibling of `<TaskDashboard />` in `frontend/app/(app)/dashboard/page.tsx` — `TaskDashboard.tsx` itself is NOT modified (FR-009, spec.md Assumptions) (depends on T011)

**Checkpoint**: User Story 1 is fully functional and independently testable — the assistant can be discovered, opened, and closed, matching the app's existing theme

---

## Phase 4: User Story 2 - Start a Conversation Instantly with Suggestion Chips (Priority: P1)

**Goal**: An empty conversation shows three suggestion chips; activating one sends that request immediately and it appears in the conversation

**Independent Test**: Open the assistant with no prior messages, confirm the three chips are visible, activate one, and confirm its request text appears in the conversation as if typed and sent (spec.md US2)

### Tests for User Story 2

- [ ] T013 [P] [US2] Component test for `SuggestionChips` — renders the three labeled chips; activating one calls the send handler immediately with no extra confirmation step — in `frontend/tests/unit/SuggestionChips.test.tsx` (FR-007, FR-008)
- [ ] T014 [US2] Extend `frontend/tests/e2e/ask-ai-widget.spec.ts` with the suggestion-chip flow: chips visible on an empty conversation, activating one sends it and it appears as a message (US2 Acceptance Scenarios 1–2) (depends on T007)

### Implementation for User Story 2

- [ ] T015 [P] [US2] Create `MessageBubble` component — renders one message, with `user` and `assistant` roles visually distinct — in `frontend/components/chat/MessageBubble.tsx` (FR-005)
- [ ] T016 [US2] Create `SuggestionChips` component — the three fixed chips ("Add a task", "Show pending tasks", "Complete a task"); activating one calls `onSelect(prompt)` immediately — in `frontend/components/chat/SuggestionChips.tsx` so T013 passes (FR-007, FR-008) (depends on T013)
- [ ] T017 [US2] Create `MessageList` component — shows `SuggestionChips` when the conversation is empty, otherwise renders a `MessageBubble` per message — in `frontend/components/chat/MessageList.tsx` (depends on T015, T016)
- [ ] T018 [US2] Wire `MessageList` into `ChatDrawer`/`AskAIWidget`, connecting chip selection to `useAskAIWidget().sendMessage` (depends on T011, T017)

**Checkpoint**: User Stories 1 AND 2 together — opening the assistant with no history shows chips, and activating one sends it and shows the exchange via the placeholder responder

---

## Phase 5: User Story 3 - Compose and Send a Message, See the Exchange (Priority: P1)

**Goal**: A user can type and send a free-text message, see it and the assistant's reply as distinct bubbles, see a "responding" indicator while a reply is pending, and cannot submit an empty message

**Independent Test**: Type a message and send it; confirm it appears as the user's own bubble, the status indicator shows the assistant is responding, and a reply bubble follows; confirm an empty/whitespace-only message cannot be sent (spec.md US3)

### Tests for User Story 3

- [ ] T019 [US3] Extend `frontend/tests/e2e/ask-ai-widget.spec.ts` with the type-and-send flow: a typed message appears as a user bubble, a reply bubble follows, and an empty/whitespace-only message is not sent (US3 Acceptance Scenarios 1–3) (depends on T014)

### Implementation for User Story 3

- [ ] T020 [P] [US3] Create `ChatInput` component — text input plus a send control; does not submit on empty/whitespace-only content; disables sending while a reply is pending — in `frontend/components/chat/ChatInput.tsx` (FR-006, FR-012)
- [ ] T021 [US3] Wire `ChatInput` into `ChatDrawer` below `MessageList`, connected to `useAskAIWidget().sendMessage` and its pending status (depends on T018, T020)
- [ ] T022 [US3] Drive `ChatHeader`'s status dot from `useAskAIWidget()`'s status (idle vs. responding) using the existing `accent.cyan`/`accent.emerald` tokens and Tailwind's built-in `animate-pulse` (FR-011, research.md R4) (depends on T009, T006)
- [ ] T023 [US3] Render a clear, friendly inline failure notice in `MessageList` when `useAskAIWidget()`'s status is an error, instead of leaving "responding" indefinitely (Edge Cases: response failure) (depends on T017, T006)

**Checkpoint**: User Stories 1–3 together deliver the full core interactive loop: open → suggest-or-type → send → see the exchange → status feedback

---

## Phase 6: User Story 4 - Close the Assistant Without Disturbing the Dashboard (Priority: P2)

**Goal**: Closing the assistant leaves the dashboard completely unaffected, and reopening it within the same visit shows the conversation exactly as it was

**Independent Test**: Note the dashboard's state, open the assistant, send a message, close it, and confirm the dashboard is unchanged; reopen the assistant and confirm the prior conversation is still there (spec.md US4)

### Tests for User Story 4

- [ ] T024 [US4] Extend `frontend/tests/e2e/ask-ai-widget.spec.ts` with the close/reopen flow: closing via the header control leaves the dashboard's layout and data unchanged, and reopening within the same visit shows the prior conversation intact (US4 Acceptance Scenarios 1–2; FR-016) (depends on T019)

### Implementation for User Story 4

- [ ] T025 [US4] Confirm/adjust `AskAIWidget` so `useAskAIWidget()` is called at the `AskAIWidget` level only (never inside `ChatDrawer`) and the drawer's open/close is a pure visibility toggle — guaranteeing the dashboard and the conversation state are both unaffected by opening/closing — in `frontend/components/chat/AskAIWidget.tsx` (FR-009, FR-016) (depends on T011)
- [ ] T026 [US4] Add a transparent click-outside-the-drawer dismissal catcher to `ChatDrawer`, additive to its existing close button and Escape key (FR-009's "MAY additionally support...") in `frontend/components/chat/ChatDrawer.tsx` (depends on T010)

**Checkpoint**: User Stories 1–4 all work independently and together

---

## Phase 7: User Story 5 - Consistent, Polished Experience on Any Device (Priority: P2)

**Goal**: The assistant remains fully usable and visually on-theme at mobile, tablet, and desktop widths, and long conversations scroll independently of the page

**Independent Test**: Open the assistant at mobile, tablet, and desktop widths and confirm the panel, header, messages, chips, and input all remain fully visible and usable, using the same theme as the rest of the app (spec.md US5)

### Tests for User Story 5

- [ ] T027 [US5] Extend `frontend/tests/e2e/ask-ai-widget.spec.ts` to run the full open → chip/type → reply → close flow at mobile, tablet, and desktop viewport sizes, asserting no clipped or overlapping elements (US5 Acceptance Scenarios 1–3; SC-003) (depends on T024)

### Implementation for User Story 5

- [ ] T028 [US5] Add responsive width behavior to `ChatDrawer` — full viewport width below the `sm:` breakpoint, a fixed ~400px panel at `sm:` and above (research.md R7) — in `frontend/components/chat/ChatDrawer.tsx` (FR-010) (depends on T010)
- [ ] T029 [US5] Confirm/adjust `MessageList`'s scroll container (bounded height, `overflow-y-auto`) so long conversations scroll independently of the page and never resize the drawer or the dashboard (FR-013) in `frontend/components/chat/MessageList.tsx` (depends on T017)
- [ ] T030 [US5] Visual audit: confirm `AskAIButton`, `ChatHeader`, `MessageBubble`, `SuggestionChips`, and `ChatInput` use only existing theme tokens (`background`, `accent.cyan`, `accent.emerald`, `glass-panel`/`glass-surface`, aurora/glow utilities) with no ad hoc colors, at every breakpoint (FR-003, SC-006)

**Checkpoint**: All five user stories are independently functional and visually polished

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T031 [P] Verify keyboard operability (tab order, visible focus, Escape-to-close, focus trap/restore) across all components in `frontend/components/chat/`
- [ ] T032 [P] Verify the drawer's slide-in/out animation is disabled under `prefers-reduced-motion`, per the existing global rule in `frontend/app/globals.css`
- [ ] T033 Run the quickstart.md 7-step manual golden-path validation end-to-end
- [ ] T034 [P] Verify `AskAIWidget` accepts an optional `responder` prop overriding `defaultResponder` with zero changes required to any other chat component (FR-015, contracts/chat-widget-interface.md)
- [ ] T035 [P] Code cleanup: remove dead code and unused exports under `frontend/components/chat/`, `frontend/hooks/useAskAIWidget.ts`, and `frontend/lib/chat-widget-responder.ts`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phase 3–7)**: All depend on Foundational completion
  - US1, US2, US3 are all P1; implement in that order — US2's chips need `MessageBubble`/drawer plumbing from US1, and US3's input reuses the send path US2 wires up
  - US4 and US5 (P2) build on top of US1's `ChatDrawer`/`AskAIWidget` and can proceed in either order, or in parallel if staffed, once Phase 5 (US3) is done
- **Polish (Phase 8)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: Depends only on Foundational (Phase 2)
- **US2 (P1)**: Depends on Foundational (Phase 2) and `AskAIWidget`/`ChatDrawer` existing (T010, T011 from US1)
- **US3 (P1)**: Depends on Foundational (Phase 2) and `MessageList` existing (T017 from US2)
- **US4 (P2)**: Depends on Foundational (Phase 2) and `AskAIWidget`/`ChatDrawer` existing (T010, T011 from US1)
- **US5 (P2)**: Depends on Foundational (Phase 2) and `ChatDrawer`/`MessageList` existing (T010 from US1, T017 from US2)

### Within Each User Story

- Tests are written before their corresponding implementation task and are expected to fail until it lands
- Types/responder before the hook; hook before any component that reads its state
- Presentational components (button, header, bubble, chips, input) before the composition that wires them together
- Story complete before moving to the next priority (or run in parallel once shared dependencies exist)

### Parallel Opportunities

- T001/T002 (Setup) can run in parallel
- T007, T008, T009 (US1 test + two presentational components) can run in parallel — none depends on an incomplete task
- T013, T015 (US2 test + `MessageBubble`) can run in parallel
- T020 (US3's `ChatInput`) can be built in parallel with other in-flight US3 work since it has no incomplete dependency
- T031, T032, T034, T035 (Polish) can all run in parallel

---

## Parallel Example: User Story 1

```bash
# Launch the test and both independent presentational components together:
Task: "Playwright e2e test for discovering/opening the assistant in frontend/tests/e2e/ask-ai-widget.spec.ts"
Task: "Create AskAIButton component in frontend/components/chat/AskAIButton.tsx"
Task: "Create ChatHeader component in frontend/components/chat/ChatHeader.tsx"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2 + 3)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 (Discover/Open)
4. Complete Phase 4: User Story 2 (Suggestion Chips)
5. Complete Phase 5: User Story 3 (Type/Send/Exchange)
6. **STOP and VALIDATE**: Run quickstart.md steps 1–3 to confirm the full open → chip-or-type → send → reply loop works
7. Deploy/demo if ready — this is the MVP (all three P1 stories)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. Add US1 → test independently → demo (assistant opens/closes, on-theme)
3. Add US2 → test independently → demo (chips work)
4. Add US3 → test independently → demo (free-text chat works) — MVP complete
5. Add US4 → test independently → demo (closing is non-disruptive, reopen preserves history)
6. Add US5 → test independently → demo (responsive/polished on every device)
7. Phase 8: Polish → final verification against all FR-/SC- IDs

### Parallel Team Strategy

With multiple developers, once Phase 5 (US3) is done:

- Developer A: US4 (Close Without Disturbing)
- Developer B: US5 (Responsive/Polished)

Both integrate independently against the same `ChatDrawer`/`MessageList` foundation.

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- [Story] label maps each task to its spec.md user story for traceability
- Every task maps to a specific FR-/SC-/US- ID from spec.md or a decision from plan.md/research.md/contracts — no task was invented without a traceable source
- This feature makes no network calls and adds no npm dependency (plan.md, research.md R1) — the `ChatResponder` swap to a live backend (`005-ai-chatbot-mcp`) is explicitly out of scope for these tasks (see contracts/chat-widget-interface.md "Implementation 2")
- Verify tests fail before implementing (TDD)
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently
- Avoid: vague tasks, same-file conflicts, cross-story dependencies that break independence
