# Implementation Plan: AI Assistant Chat Widget (Floating Ask AI Drawer)

**Branch**: `006-ai-chat-widget` | **Date**: 2026-08-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/006-ai-chat-widget/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Add a floating "Ask AI" control to the task dashboard that opens a
right-anchored, glassmorphism chat drawer matching the app's existing dark
theme (already defined in `frontend/tailwind.config.ts` and
`frontend/app/globals.css` — no new theme tokens invented). The drawer
shows a header (title, status dot, close), scrollable message bubbles, an
input with send, and three suggestion chips. This plan builds only the
presentation/interaction shell: a small `useAskAIWidget` hook owns local
conversation state and calls one pluggable "responder" function to get a
reply. For now that responder is a deterministic placeholder (so the shell
is fully demonstrable and testable on its own, per FR-014); swapping it for
a real call to `005-ai-chatbot-mcp`'s `POST /api/{user_id}/chat` endpoint
later requires touching only that one function, not the drawer, header,
bubbles, or input (FR-015). No new npm dependencies are introduced — icons
are hand-drawn inline SVG and the slide-in animation is a Tailwind keyframe,
consistent with how this codebase already does both (`Dialog.tsx`,
`aurora-float`/`fade-up` in `tailwind.config.ts`).

## Technical Context

**Language/Version**: TypeScript 5 / Node 20+ (matches existing `frontend/package.json`) — no backend change in this feature
**Primary Dependencies**: React 19 + Next.js 16 App Router (existing) + Tailwind CSS (existing) — no new npm packages; OpenAI ChatKit itself is intentionally **not** added yet (see Constitution Check deviation below)
**Storage**: N/A — conversation state for this feature is transient, in-memory (component/hook state) only; no database, no new table (contrast with `005-ai-chatbot-mcp`'s persisted `conversations`/`messages`, which this widget does not yet call)
**Testing**: Vitest + Testing Library (`frontend/tests/unit`) for the hook and components; Playwright (`frontend/tests/e2e`) for the visual/responsive golden path (existing layout, no new tooling)
**Target Platform**: Modern browsers, existing Next.js deployment target (unchanged)
**Project Type**: Web — frontend-only change within the existing `frontend/` tree; no backend files touched
**Performance Goals**: Drawer open/close transition completes within ~300ms (perceived as smooth, not instant/jarring — FR-002); "responding" status becomes visible within 200ms of send (SC-005)
**Constraints**: MUST NOT modify `TaskDashboard.tsx` or any existing dashboard component (FR-009, spec Assumptions); MUST NOT introduce a new UI dependency/library where the existing stack (React + Tailwind + hand-rolled SVG) already suffices (Constitution II: Tailwind utility classes, no inline styles); MUST keep the reply-producing logic swappable behind one function boundary (FR-015)
**Scale/Scope**: One floating control, one drawer, ~6 new small components, one hook, one placeholder responder; zero new routes, zero new backend endpoints, zero new database tables

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Gate | Requirement | Status |
|---|---|---|
| I. Spec-Driven Development | Feature has `specs/006-ai-chat-widget/spec.md`; this plan and its PHR are recorded under `history/prompts/006-ai-chat-widget/`; no hand-written app code outside the Claude-Code-generated flow | PASS |
| II. Frontend (Next.js App Router) | New components live under `frontend/components/chat/`, App Router structure unchanged; Tailwind utility classes only, no inline styles; widget is a Client Component (`"use client"`) since it's inherently interactive, consistent with `Dialog.tsx`/`Button.tsx`; no direct `fetch` calls anywhere in this feature (the placeholder responder makes none at all) | PASS |
| III. Backend (FastAPI, user isolation) | Not engaged — this feature makes no backend calls | N/A |
| IV. Database & Auth | Not engaged — no persistence introduced; `WidgetMessage` is transient client state, not a database entity | N/A |
| V. Conversational AI Interface (ChatKit + Agents SDK) | Constitution mandates the chatbot frontend **MUST be built with OpenAI ChatKit** | **DEVIATION — justified, see Complexity Tracking** |
| VI. MCP Tool Server & Stateless Chat Architecture | Not engaged — no MCP/agent calls originate from this feature | N/A |
| Technology Stack (fixed) | ChatKit is named in the fixed Phase II+III stack table for the chat frontend | **DEVIATION — same justification, see Complexity Tracking** |
| Dev Workflow — spec→plan→tasks→implement order | Follows an approved `spec.md`; `/sp.tasks` has not yet run | PASS (in progress) |
| Dev Workflow — no hardcoded secrets | No secrets involved — no network calls in this feature | PASS |
| Dev Workflow — smallest viable diff | New, isolated files only; zero edits to `TaskDashboard.tsx` or other existing dashboard components | PASS |

One deviation identified (Principle V / Technology Stack — ChatKit), justified below in Complexity Tracking. All other gates pass.

> 📋 **Architectural decision detected**: shipping the "Ask AI" chat surface
> as a hand-rolled component now, with OpenAI ChatKit deliberately deferred
> to a tracked follow-up swap, is a cross-cutting choice with multiple
> viable alternatives (build custom-then-swap vs. adopt ChatKit immediately
> against a placeholder backend) and long-term consequences for how the
> chat UI evolves. Document reasoning and tradeoffs? Run `/sp.adr
> defer-chatkit-custom-shell-first`. (Not created — awaiting your consent.)

## Project Structure

### Documentation (this feature)

```text
specs/006-ai-chat-widget/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
│   └── chat-widget-interface.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
frontend/
├── app/(app)/dashboard/
│   └── page.tsx                          # [MODIFY] render <AskAIWidget /> as a sibling of <TaskDashboard /> — TaskDashboard itself untouched (FR-009)
├── components/chat/
│   ├── AskAIWidget.tsx                    # [NEW] top-level composition: owns open/closed + conversation state via useAskAIWidget, renders AskAIButton + ChatDrawer
│   ├── AskAIButton.tsx                    # [NEW] floating control, fixed bottom-right, sparkle icon (inline SVG), "Ask AI" label
│   ├── ChatDrawer.tsx                     # [NEW] right-anchored sliding panel: portal-to-body, backdrop click-catcher, Escape-to-close, focus management (mirrors app/Dialog.tsx's accessibility pattern, different layout/animation)
│   ├── ChatHeader.tsx                     # [NEW] "Ask AI" title, status dot (idle/responding/error), close button
│   ├── MessageList.tsx                    # [NEW] scrollable message area, auto-scrolls to latest, renders SuggestionChips when empty
│   ├── MessageBubble.tsx                  # [NEW] one bubble, user vs. assistant styling
│   ├── SuggestionChips.tsx                # [NEW] "Add a task" / "Show pending tasks" / "Complete a task" — sends immediately on click (FR-008)
│   └── ChatInput.tsx                      # [NEW] text input + send button; blocks empty/whitespace-only and blocks new sends while a reply is pending (FR-006, FR-012)
├── hooks/
│   └── useAskAIWidget.ts                  # [NEW] conversation state (messages, status), sendMessage(text), accepts an injectable responder (default: placeholder — see contracts/chat-widget-interface.md)
├── lib/
│   └── chat-widget-responder.ts           # [NEW] default placeholder responder implementation (FR-014); the seam that gets swapped for a real 005-ai-chatbot-mcp call later (FR-015) — not lib/api.ts, since it makes no network call yet
├── types/
│   └── chat-widget.ts                     # [NEW] WidgetMessage, Suggestion, ChatResponder types
└── tests/
    ├── unit/
    │   ├── useAskAIWidget.test.ts         # [NEW] message ordering, empty-input rejection (FR-006), pending-blocks-send (FR-012), reopen preserves state (FR-016)
    │   └── SuggestionChips.test.tsx       # [NEW] click sends immediately (FR-008)
    └── e2e/
        └── ask-ai-widget.spec.ts          # [NEW] golden path across mobile/tablet/desktop viewports (SC-003), open→chip→reply→close→dashboard-unchanged (SC-001)
```

**Structure Decision**: Pure frontend addition inside the existing
`frontend/` tree — no backend files are touched and no new top-level
directory is introduced. The widget is deliberately isolated under
`components/chat/` + one hook + one small responder module, and is wired
into the dashboard route at the page level (`app/(app)/dashboard/page.tsx`)
rather than the shared `(app)/layout.tsx`, so it never renders on the
sign-in/sign-up screens (spec Assumptions) and `TaskDashboard.tsx` needs no
edit at all.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|---------------------------------------|
| Chat UI built as a hand-rolled component (`ChatDrawer`/`MessageBubble`/etc.) instead of the OpenAI ChatKit web component (Principle V / Technology Stack) | Spec `006-ai-chat-widget` explicitly scopes this feature to the presentation shell only, per the user's own instruction to keep it "modular and ready for OpenAI ChatKit integration." Real ChatKit needs a working backend chat/session flow to be meaningful, which is delivered by the separate `005-ai-chatbot-mcp` feature — building the visual shell first lets it ship and be tested independently (FR-014) while that backend matures. | Adopting ChatKit immediately, wired to a stub/placeholder backend, was considered and rejected for now: ChatKit's session-token/hosted-thread model would either need throwaway scaffolding to fake a backend session (wasted work once `005` is ready) or a premature, tightly-coupled integration before `005`'s contract is implemented. The custom-shell-first approach keeps the diff smallest-viable and isolates the eventual ChatKit swap to a single, tracked follow-up change (FR-015's responder seam), rather than a permanent deviation. |
