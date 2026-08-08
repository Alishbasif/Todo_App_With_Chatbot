# Quickstart: AI Assistant Chat Widget

## Prerequisites

- Everything required by `specs/frontendspecs/quickstart.md` (this feature
  is a pure addition to the existing frontend; no backend or database setup
  is needed to see it working, since it ships with a placeholder responder)

## Install & run

```bash
cd frontend
npm install    # no new dependencies added by this feature
npm run dev
```

Sign in and open the dashboard at `http://localhost:3000/dashboard`.

## Running tests

```bash
cd frontend
npm run test:watch -- useAskAIWidget      # hook: ordering, validation, pending-blocks-send
npm run test:watch -- SuggestionChips     # chip click sends immediately
npm run test:e2e -- ask-ai-widget.spec.ts # golden path across viewport sizes
```

## Verifying the golden path manually

1. **Discover and open** (US1): load `/dashboard`, confirm the floating
   "Ask AI" control (sparkle icon) is visible and doesn't overlap dashboard
   controls; click it and confirm the drawer slides in smoothly from the
   right, showing a header with "Ask AI," a status dot, and a close button.
2. **Suggestion chips** (US2): with no messages yet, confirm the three
   chips ("Add a task," "Show pending tasks," "Complete a task") are
   visible; click one and confirm it appears immediately in the
   conversation as if typed and sent, followed by a placeholder assistant
   reply.
3. **Type and send** (US3): type a message, send it, confirm it appears as
   a distinctly-styled user bubble, the status indicator shows
   "responding," and a distinctly-styled assistant bubble follows. Try
   sending an empty/whitespace-only message and confirm nothing is added.
4. **Close without disturbing the dashboard** (US4): note the dashboard's
   current task list/scroll position, open the assistant, send a message,
   close it via the close button, and confirm the dashboard is pixel-for-
   pixel exactly as it was — no reload, no lost state.
5. **Responsive/consistent** (US5): resize the browser to mobile, tablet,
   and desktop widths (or use device emulation) and confirm the drawer,
   header, messages, chips, and input all remain fully visible and usable
   at each size, with the same dark/cyan/emerald glass theme as the rest of
   the app.
6. **Pending blocks new sends** (Edge Case): send a message, and while the
   placeholder reply is still pending, try sending another — confirm it is
   not accepted until the first reply resolves.
7. **Reopen preserves conversation** (FR-016): close the drawer after
   exchanging a few messages, reopen it, and confirm the prior conversation
   is still there rather than reset.
