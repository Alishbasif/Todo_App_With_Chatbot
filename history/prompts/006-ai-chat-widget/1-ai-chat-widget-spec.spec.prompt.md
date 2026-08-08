---
id: 1
title: AI Chat Widget UI Spec
stage: spec
date: 2026-08-08
surface: agent
model: claude-sonnet-5
feature: 006-ai-chat-widget
branch: 006-ai-chat-widget
user: Alishba Asif
command: /sp.specify
labels: [phase-3, chatbot, ui, frontend, spec]
links:
  spec: specs/006-ai-chat-widget/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/006-ai-chat-widget/spec.md
 - specs/006-ai-chat-widget/checklists/requirements.md
tests:
 - none (spec authoring stage; no automated tests apply)
---

## Prompt

edit the file and Add a modern AI chatbot to the existing Todo app UI.

* Add a floating **"Ask AI"** button with an AI/sparkle icon.
* On click, open a **right-side glassmorphism chat drawer** with a smooth slide-in animation.
* Match the existing theme: dark #09090B, Cyan + Emerald accents, aurora glow, blur, translucent cards and subtle borders.
* Chat header: **Ask AI**, status indicator, and close button.
* Add polished user/assistant message bubbles.
* Add a modern message input with send button.
* Add suggestion chips: **"Add a task"**, **"Show pending tasks"**, **"Complete a task"**.
* Make it responsive and visually polished.
* Do not change the existing Todo dashboard design.
* Keep the chatbot component modular and ready for **OpenAI ChatKit integration**.

## Response snapshot

Created feature branch `006-ai-chat-widget` (via `create-new-feature.ps1
-Number 6 -ShortName "ai-chat-widget"` — highest prior branch/spec number
was 5, from `005-ai-chatbot-mcp`) and wrote
`specs/006-ai-chat-widget/spec.md`: "AI Assistant Chat Widget (Floating Ask
AI Drawer)".

Before writing, verified the requested visual language against the actual
codebase rather than assuming it: `frontend/tailwind.config.ts` already
defines `background: #09090B`, `accent.cyan: #22D3EE`,
`accent.emerald: #10B981`, aurora gradient/keyframe utilities, and
`frontend/app/globals.css` already defines a `bg-surface/60 backdrop-blur-xl`
translucent-card pattern with hairline borders — so the spec's visual
requirements describe the *existing* theme precisely rather than inventing
one.

Scoped this spec deliberately to the **presentation/interaction shell
only** — floating control, sliding drawer, header/status/close, message
bubbles, input/send, suggestion chips, responsiveness, and non-disruption
of the dashboard — explicitly delegating the actual natural-language
task-management behavior to the already-specified `005-ai-chatbot-mcp`
capability, per the user's own instruction to keep it "modular and ready
for OpenAI ChatKit integration" (i.e., build the shell now, wire the real
brain in later).

Spec contents:
- 5 prioritized, independently testable user stories: Discover & Open (P1),
  Start via Suggestion Chips (P1), Compose/Send/See Exchange (P1), Close
  Without Disturbing the Dashboard (P2), Consistent & Responsive Across
  Devices (P2).
- 5 edge cases (send-while-responding, response failure, resize/rotate
  mid-session, reopen-preserves-conversation, dashboard untouched while
  open).
- 16 functional requirements (FR-001..FR-016) covering the floating
  control, slide-in panel, theme conformance, header contents, message
  bubbles, input validation (no empty sends), suggestion chips (send
  immediately), non-disruption of the dashboard, responsiveness, response-
  pending indication, no out-of-order sends, independent scrolling, and —
  critically — that the shell must work standalone and the answer-producing
  logic must be swappable (FR-014, FR-015), directly encoding "modular and
  ready for ChatKit integration" as testable requirements without naming
  any framework.
- Key Entities: Widget Message (presentation-level, distinct from the
  backend-persisted `Message` entity in `005-ai-chatbot-mcp`), Suggestion.
- 6 measurable, technology-agnostic Success Criteria (SC-001..SC-006).
- Assumptions section documenting 6 informed defaults (shell-only scope,
  where the widget appears, chips send immediately, session-scoped reopen
  persistence vs. full reload persistence being the other spec's concern,
  design-judgment latitude on spacing/timing, zero impact on the existing
  dashboard).

Zero [NEEDS CLARIFICATION] markers were used — the user's description was
specific enough (exact hex-equivalent colors already verified against the
live theme, exact chip labels, exact header contents) to resolve every
otherwise-open point with a documented, low-risk default.

Generated `specs/006-ai-chat-widget/checklists/requirements.md` and
validated the spec against all Content Quality / Requirement Completeness /
Feature Readiness items — all passed on the first iteration; no spec
revisions were needed.

## Outcome

- ✅ Impact: Phase III now has a dedicated, verified-against-the-real-theme
  spec for the chat widget's UI shell, cleanly decoupled from the AI/MCP
  backend spec (`005-ai-chatbot-mcp`) so the two can be planned/implemented
  on independent timelines, exactly matching the user's "modular, ready for
  ChatKit integration" intent.
- 🧪 Tests: None — spec-authoring stage; acceptance scenarios in the spec
  itself define the future test surface (including a visual/responsive
  test pass across mobile/tablet/desktop).
- 📁 Files: `specs/006-ai-chat-widget/spec.md` (new),
  `specs/006-ai-chat-widget/checklists/requirements.md` (new), this PHR.
- 🔁 Next prompts: Run `/sp.plan` for `006-ai-chat-widget` to design the
  actual component structure (e.g., a `ChatWidget` shell with an injectable
  message-handling contract), reusing `frontend/tailwind.config.ts` tokens
  and the `bg-surface/60 backdrop-blur-xl` card pattern already established
  in `frontend/app/globals.css`; the plan should explicitly wire toward
  `005-ai-chatbot-mcp`'s `POST /api/{user_id}/chat` contract as the
  eventual "swappable" answer source (FR-015).
- 🧠 Reflection: Splitting the chatbot's UI shell from its AI/backend logic
  into two specs (006 vs. 005) mirrors the Phase II frontend/backend split
  in this repo and lets the visually-focused work proceed without blocking
  on or duplicating the MCP/Agents SDK design already committed to
  `005-ai-chatbot-mcp`'s plan.

## Evaluation notes (flywheel)

- Failure modes observed: none.
- Graders run and results (PASS/FAIL): Spec Quality Checklist — PASS (all
  15 items) on iteration 1.
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): During `/sp.plan`, confirm the
  chosen component boundary lets FR-014/FR-015 (shell works standalone;
  answer source is swappable) be demonstrated with a trivial
  echo/placeholder responder before `005-ai-chatbot-mcp`'s real endpoint is
  wired in.
