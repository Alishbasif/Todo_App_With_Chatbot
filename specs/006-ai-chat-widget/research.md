# Phase 0 Research: AI Assistant Chat Widget

All Technical Context items were resolvable from the existing frontend
codebase and the spec's own scoping decisions — no `NEEDS CLARIFICATION`
markers remained. This file records the concrete implementation decisions.

## R1: No new npm dependencies for icons or animation

**Decision**: Use a hand-drawn inline SVG for the sparkle/AI icon and
Tailwind CSS keyframes (added to `tailwind.config.ts`) for the drawer's
slide-in/out transition. No icon library (e.g., lucide-react) and no
animation library (e.g., framer-motion) is added.

**Rationale**: `frontend/package.json` currently has zero icon or animation
dependencies, and the existing codebase already solves both problems this
way — `Dialog.tsx` uses `animate-fade-in`/`animate-fade-up` (defined in
`tailwind.config.ts`), and `tailwind.config.ts` already defines the
`aurora-float` keyframe pattern this plan follows for the new
`drawer-slide-in`/`drawer-slide-out` keyframes. Matching the established
pattern keeps the diff smallest-viable (Constitution Dev Workflow gate) and
avoids a dependency for one small, one-off animation.

**Alternatives considered**: `framer-motion` — more ergonomic for complex
gesture-driven animation, but this drawer only needs a single
translate-X transition, which plain CSS keyframes already handle cleanly
and consistently with the rest of the app.

## R2: Drawer is its own component, not a reuse of `Dialog`

**Decision**: Build a new `ChatDrawer` component rather than extending or
reusing `components/ui/Dialog.tsx` directly, but deliberately mirror its
accessibility pattern: portal-to-`document.body`, `role="dialog"` +
`aria-modal`, Escape-to-close, focus trap while open, and restoring focus
to the trigger on close.

**Rationale**: `Dialog` is a centered, fade-in modal sized to its content
(`max-w-md`); this feature needs a full-height panel anchored to the right
edge with a slide-in transition and a fundamentally different set of
internal regions (header/messages/input) — forcing that into `Dialog`'s
existing API would require prop-branching its layout, effectively creating
two components inside one file. Keeping them separate is simpler, while
copying the proven accessibility behavior keeps overlay UX consistent
app-wide.

**Alternatives considered**: Generalizing `Dialog` to accept a `variant:
"modal" | "drawer"` prop — rejected as unnecessary abstraction for a
single current consumer (the "smallest viable diff" / "no premature
abstraction" project guidance).

## R3: New Tailwind keyframes for the slide-in drawer

**Decision**: Add `drawer-slide-in` / `drawer-slide-out` keyframes (and
matching `animation` entries) to `tailwind.config.ts`, following the exact
pattern already used for `aurora-float`, `fade-up`, and `fade-in`.

**Rationale**: Consistent with the codebase's existing convention of
defining named, reusable keyframes/animations in one place rather than
inline `style` props (Constitution II: "No inline styles").

**Alternatives considered**: Tailwind's `transition` + conditional
`translate-x-full`/`translate-x-0` utility classes toggled by React state
— viable and simpler for a single mount/unmount, but a named keyframe
animation composes more predictably with the portal-mount lifecycle
(animate in on mount, animate out before unmount) and matches how the
existing `Dialog` already handles its own fade lifecycle.

## R4: Status indicator uses Tailwind's built-in `animate-pulse`

**Decision**: The header's status dot uses Tailwind's built-in
`animate-pulse` utility (no config change needed) combined with the
existing `accent.emerald` (idle/ready) and `accent.cyan` (responding) color
tokens.

**Rationale**: `animate-pulse` ships with Tailwind core and needs no
addition to `tailwind.config.ts`; reusing the existing accent tokens keeps
the status dot visually part of the same palette as the rest of the app
rather than introducing a new color.

**Alternatives considered**: A custom pulsing keyframe — rejected as
redundant; Tailwind's built-in utility already produces the desired effect.

## R5: Swappable reply source — the `useAskAIWidget` hook + responder seam

**Decision**: A single hook, `useAskAIWidget`, owns all conversation state
(the message list, whether a reply is pending, error state) and calls
exactly one injected function — `ChatResponder` (type defined in
`types/chat-widget.ts`) — to obtain a reply for a given message plus prior
history. The default `ChatResponder`, in
`lib/chat-widget-responder.ts`, is a deterministic placeholder (e.g.,
acknowledging the request without calling any network API). No component
(`AskAIWidget`, `ChatDrawer`, `ChatHeader`, `MessageList`, `MessageBubble`,
`ChatInput`, `SuggestionChips`) ever calls a responder itself or knows
whether it's real or a placeholder.

**Rationale**: This is the direct implementation of FR-014 (shell provably
works standalone) and FR-015 (reply source swappable without touching
layout/interaction code). When `005-ai-chatbot-mcp`'s
`POST /api/{user_id}/chat` contract is ready to wire in, the only new code
is a second `ChatResponder` implementation (calling `lib/api.ts`, per
Constitution II's centralized-API-client rule) passed into
`useAskAIWidget` — zero changes to any file listed above it.

**Alternatives considered**: Wiring a live network call into the hook
directly from the start — rejected; it would violate FR-014 (shell must be
demonstrable without a live backend) and would need to be ripped out and
reworked once `005-ai-chatbot-mcp` lands, rather than cleanly extended.

## R6: Mount point — dashboard page, not the shared layout

**Decision**: Render `<AskAIWidget />` from `app/(app)/dashboard/page.tsx`,
as a sibling of `<TaskDashboard />`, not from `app/(app)/layout.tsx`.

**Rationale**: `app/(app)/layout.tsx` also wraps the sign-in/sign-up
screens; mounting there would show the assistant on unauthenticated auth
pages, contradicting the spec's Assumption that it appears only on
signed-in task-management screens. Mounting at the page level also
guarantees `TaskDashboard.tsx` requires zero edits (FR-009's "do not alter
the existing dashboard" is satisfied structurally, not just behaviorally).

**Alternatives considered**: Adding a route-group check inside the shared
layout (`if (pathname === "/dashboard") ...`) — rejected as needless
indirection when the page-level mount achieves the same result more
directly.

## R7: Responsive behavior

**Decision**: The drawer is a fixed-width right-anchored panel
(`~400px`) at `sm:` breakpoint and above, and expands to full viewport
width below it, using Tailwind's existing responsive-prefix convention
(no new breakpoints).

**Rationale**: Matches common right-drawer responsive behavior and
directly satisfies FR-010/SC-003 (no clipped/overlapping content at any
common width) using only Tailwind utilities already available in this
project.

**Alternatives considered**: A fixed width at all breakpoints — rejected,
would overflow or leave unusably little room on narrow mobile viewports.

## R8: Testing strategy

**Decision**: Unit-test `useAskAIWidget` and `SuggestionChips` with Vitest
+ Testing Library (message ordering, empty-input rejection, pending-blocks-
send, chip-click-sends-immediately, reopen-preserves-conversation); cover
the full visual/responsive golden path with one Playwright e2e spec across
mobile/tablet/desktop viewport sizes. No visual regression tooling is
introduced — existing Playwright screenshots/assertions suffice at this
scale.

**Rationale**: Matches the existing `frontend/tests/{unit,e2e}` layout and
tooling; the hook's logic (ordering, validation, blocking) is exactly what
unit tests are good at, while cross-viewport visual correctness is exactly
what the existing Playwright e2e setup is for.

**Alternatives considered**: A dedicated visual-regression/screenshot-diff
tool — out of scope; not used elsewhere in this project.
