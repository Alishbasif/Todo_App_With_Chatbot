---
id: 2
title: AI Chat Widget Implementation Plan
stage: plan
date: 2026-08-08
surface: agent
model: claude-sonnet-5
feature: 006-ai-chat-widget
branch: 006-ai-chat-widget
user: Alishba Asif
command: /sp.plan
labels: [phase-3, chatbot, ui, frontend, plan]
links:
  spec: specs/006-ai-chat-widget/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/006-ai-chat-widget/plan.md
 - specs/006-ai-chat-widget/research.md
 - specs/006-ai-chat-widget/data-model.md
 - specs/006-ai-chat-widget/contracts/chat-widget-interface.md
 - specs/006-ai-chat-widget/quickstart.md
tests:
 - none (planning stage; no automated tests apply)
---

## Prompt

edit the file with Add a modern AI chatbot to the existing Todo app UI.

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

Ran `.specify/scripts/powershell/setup-plan.ps1 -Json` (confirmed branch
`006-ai-chat-widget`) and produced the full Phase 0/Phase 1 planning
artifact set for `specs/006-ai-chat-widget/spec.md`.

Investigated the real frontend codebase before designing anything:
`components/ui/Dialog.tsx` (portal + focus-trap + Escape-to-close +
`glass-panel` pattern), `components/ui/Button.tsx` (variant/size
conventions), `app/globals.css` (`.glass-surface`/`.glass-panel` already
matches "glassmorphism"), `tailwind.config.ts` (keyframe/animation
convention already used for `aurora-float`/`fade-up`/`fade-in`),
`app/(app)/layout.tsx` + `app/(app)/dashboard/page.tsx` (layout wraps
sign-in/sign-up too, so the widget must mount at the page level, not the
shared layout), and `package.json` (zero icon/animation libraries — so the
plan adds none).

- **plan.md**: Technical Context confirms a pure frontend-only change (no
  backend, no database, no new npm dependencies). The Constitution Check
  table walks every principle; most PASS, but Principle V (chatbot frontend
  MUST be built with OpenAI ChatKit) and the fixed Technology Stack row are
  marked **DEVIATION — justified** rather than silently passed or silently
  violated, because this spec deliberately builds a hand-rolled shell now
  and defers ChatKit to a tracked follow-up (matching the user's own
  "ready for ChatKit integration" phrasing). Filled the Complexity Tracking
  table with that one justified deviation and its rejected simpler
  alternative (wiring ChatKit against a throwaway stub backend now).
  Surfaced an ADR suggestion (not created — awaiting consent):
  `/sp.adr defer-chatkit-custom-shell-first`. Project Structure lists every
  new file under `frontend/components/chat/`, one new hook
  (`useAskAIWidget`), one responder module, one types file, and the single
  line changed in `app/(app)/dashboard/page.tsx` — `TaskDashboard.tsx`
  itself is never touched.
- **research.md**: 8 decisions (R1–R8) — no new icon/animation
  dependencies (hand-rolled SVG + Tailwind keyframes, matching existing
  `Dialog`/`aurora-float` conventions); `ChatDrawer` built as its own
  component rather than overloading `Dialog` (different layout/animation,
  avoids premature abstraction); new `drawer-slide-in`/`drawer-slide-out`
  Tailwind keyframes; status dot reuses Tailwind's built-in `animate-pulse`
  plus existing `accent.cyan`/`accent.emerald` tokens (zero config
  addition); the `useAskAIWidget` + `ChatResponder` swappable-seam design
  that directly implements FR-014/FR-015; mount point is
  `app/(app)/dashboard/page.tsx` (not the shared layout, since that also
  wraps sign-in/sign-up); responsive drawer width via existing Tailwind
  breakpoints; Vitest+Testing Library for the hook/chips, Playwright for
  the cross-viewport visual golden path.
- **data-model.md**: `WidgetMessage` and `Suggestion` — explicitly
  transient, client-only types (not database entities), with a note
  explaining they intentionally don't unify with `005-ai-chatbot-mcp`'s
  persisted `Message` shape; documents the `ChatResponder` function type as
  the behavioral (not data) contract.
- **contracts/chat-widget-interface.md**: the full `ChatResponder`
  in-process interface contract (since this feature makes no network
  calls, there's no REST contract to write) — its placeholder
  implementation (this feature), its future live implementation (calling
  `005-ai-chatbot-mcp`'s `POST /api/{user_id}/chat` through `lib/api.ts`,
  out of scope here), and the zero-required-props `AskAIWidget` contract.
- **quickstart.md**: install/test commands and a 7-step manual walkthrough
  covering every user story plus the pending-blocks-send and
  reopen-preserves-conversation edge cases.
- Ran `update-agent-context.ps1 -AgentType claude` again; confirmed (as in
  the prior `005-ai-chatbot-mcp` plan) that it only introduces a stray BOM
  byte in this repo's `CLAUDE.md` with no real content change, and reverted
  it with `git checkout -- CLAUDE.md`.

## Outcome

- ✅ Impact: `006-ai-chat-widget` now has a complete, constitution-checked
  implementation plan ready for `/sp.tasks`. Every FR-001–FR-016 and every
  user story US1–US5 from spec.md traces to a specific new file or contract
  clause. The one real constitutional tension in this work (custom UI vs.
  the ChatKit mandate) was surfaced honestly via Complexity Tracking and an
  ADR offer, not glossed over.
- 🧪 Tests: None run — planning stage. Test strategy documented in
  research.md R8 and reflected in Project Structure (hook/chip unit tests,
  one cross-viewport e2e spec).
- 📁 Files: `specs/006-ai-chat-widget/{plan.md, research.md, data-model.md,
  quickstart.md, contracts/chat-widget-interface.md}` (all new), this PHR.
- 🔁 Next prompts: Run `/sp.tasks` for `006-ai-chat-widget`. Optionally run
  `/sp.adr defer-chatkit-custom-shell-first` first to record the
  ChatKit-deferral decision surfaced above.
- 🧠 Reflection: The most important design choice in this plan is the
  `ChatResponder` seam (research.md R5) — it's what makes the Constitution
  V deviation temporary and bounded rather than open-ended: swapping in
  `005-ai-chatbot-mcp`'s real endpoint later is a one-function change, not
  a rewrite.

## Evaluation notes (flywheel)

- Failure modes observed: `update-agent-context.ps1` remains a no-op for
  this repo's `CLAUDE.md` (confirmed a second time) — worth a durable note
  rather than rediscovering it on every `/sp.plan` run.
- Graders run and results (PASS/FAIL): Constitution Check — 9 of 10 rows
  PASS/N/A, 1 row (Principle V / Technology Stack) explicitly marked
  DEVIATION with a filled Complexity Tracking justification; no
  unjustified violations.
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): During `/sp.tasks`, confirm
  the generated tasks keep the `ChatResponder` swap as its own explicitly
  out-of-scope/follow-up note, so a future implementer doesn't
  accidentally wire real network calls into this feature's placeholder
  responder.
