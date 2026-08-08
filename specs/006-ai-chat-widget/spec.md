# Feature Specification: AI Assistant Chat Widget (Floating Ask AI Drawer)

**Feature Branch**: `006-ai-chat-widget`
**Created**: 2026-08-08
**Status**: Draft
**Input**: User description: "Add a modern AI chatbot to the existing Todo app UI. Add a floating 'Ask AI' button with an AI/sparkle icon. On click, open a right-side glassmorphism chat drawer with a smooth slide-in animation. Match the existing theme: dark #09090B, Cyan + Emerald accents, aurora glow, blur, translucent cards and subtle borders. Chat header: Ask AI, status indicator, and close button. Add polished user/assistant message bubbles. Add a modern message input with send button. Add suggestion chips: 'Add a task', 'Show pending tasks', 'Complete a task'. Make it responsive and visually polished. Do not change the existing Todo dashboard design. Keep the chatbot component modular and ready for OpenAI ChatKit integration."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Discover and Open the Assistant (Priority: P1)

As a signed-in user working in my task dashboard, I notice a floating "Ask
AI" control and can open an assistant panel from it at any time, so that
help is always one click away without leaving what I'm doing.

**Why this priority**: If the assistant can't be discovered and opened
reliably, nothing else about it matters — this is the entry point for every
other capability in this feature.

**Independent Test**: Can be fully tested by loading the dashboard,
confirming the floating control is visible, clicking it, and confirming a
panel slides in from the right edge of the screen with a smooth animation
rather than appearing abruptly.

**Acceptance Scenarios**:

1. **Given** a signed-in user viewing their task dashboard, **When** the
   page has loaded, **Then** a floating control with a distinct AI/sparkle
   icon and an "Ask AI" label is visible and does not overlap or obscure
   existing dashboard controls.
2. **Given** the floating control is visible, **When** the user activates
   it, **Then** a chat panel slides in from the right edge of the screen
   with a smooth transition (not an instant appearance or a jarring jump).
3. **Given** the chat panel is open, **When** the user looks at it, **Then**
   they see a header identifying it as "Ask AI," a status indicator, and a
   clearly visible way to close it.

---

### User Story 2 - Start a Conversation Instantly with Suggestion Chips (Priority: P1)

As a user opening the assistant for the first time, I see a few ready-made
suggestions for common requests ("Add a task," "Show pending tasks,"
"Complete a task") and can start a conversation by picking one, so that I
don't have to think of the right phrasing or type anything.

**Why this priority**: First-time and casual use of a conversational
assistant is dominated by "what do I even say to it" hesitation;
ready-made suggestions remove that barrier and demonstrate value
immediately.

**Independent Test**: Can be fully tested by opening the assistant with no
prior conversation, confirming the three named suggestion chips are
visible, activating one, and confirming its request text appears in the
conversation as if the user had typed and sent it.

**Acceptance Scenarios**:

1. **Given** a newly opened assistant panel with no prior messages in the
   session, **When** the user views the panel, **Then** suggestion chips
   labeled "Add a task," "Show pending tasks," and "Complete a task" are
   visible.
2. **Given** the suggestion chips are visible, **When** the user activates
   one, **Then** the corresponding request is sent into the conversation
   immediately, without requiring the user to also press a separate send
   control.

---

### User Story 3 - Compose and Send a Message, See the Exchange (Priority: P1)

As a user with something specific to say, I can type a free-text message
into the assistant and send it, and I can clearly see my own message and
the assistant's reply as the conversation grows, so I can follow the
back-and-forth naturally.

**Why this priority**: Free-text input is the core interaction of a chat
assistant beyond canned suggestions; without a working input/send/display
loop, the assistant is not usable for anything beyond the three preset
chips.

**Independent Test**: Can be fully tested by typing a message into the
input, sending it, and confirming it appears as a distinctly styled
"my message" bubble, followed by a distinctly styled assistant reply
bubble.

**Acceptance Scenarios**:

1. **Given** the assistant panel is open, **When** the user types a message
   and activates send, **Then** the message appears immediately in the
   conversation as the user's own bubble, visually distinct from assistant
   bubbles.
2. **Given** a message has just been sent, **When** the assistant is
   preparing its reply, **Then** the status indicator or conversation view
   clearly shows the assistant is responding, so the user is never left
   wondering if anything happened.
3. **Given** the user's input is empty or contains only whitespace, **When**
   they attempt to send it, **Then** nothing is sent and no empty bubble is
   added to the conversation.

---

### User Story 4 - Close the Assistant Without Disturbing the Dashboard (Priority: P2)

As a user who has finished asking the assistant something, I can close its
panel and immediately return to my task dashboard exactly as it was, so
that the assistant feels like an overlay, not a separate page or a
disruption to my work.

**Why this priority**: Trust in a floating assistant depends on it staying
out of the way of the primary task-management experience when not in use;
this is what keeps it "non-intrusive" rather than a competing interface.

**Independent Test**: Can be fully tested by noting the state of the
dashboard, opening the assistant, sending a message, closing the assistant,
and confirming the dashboard is unchanged and unaffected (no reload, no
lost scroll position, no altered task data).

**Acceptance Scenarios**:

1. **Given** the assistant panel is open, **When** the user activates its
   close control, **Then** the panel closes (with a smooth transition) and
   the dashboard underneath is fully visible and interactive again.
2. **Given** the user closes the assistant, **When** they look at the task
   dashboard, **Then** its layout, data, and state are exactly as they were
   before the assistant was opened — the assistant never modifies or
   reloads the dashboard itself.

---

### User Story 5 - Consistent, Polished Experience on Any Device (Priority: P2)

As a user on a phone, tablet, or desktop, the assistant looks and behaves
like a natural part of this app — same dark theme, same accent colors, same
glass/blur styling — and adapts sensibly to my screen size, so it never
feels like a bolted-on, generic chat widget.

**Why this priority**: A visually inconsistent or broken-on-mobile
assistant undermines confidence in the whole app, even if the underlying
conversation logic works perfectly.

**Independent Test**: Can be fully tested by opening the assistant at
mobile, tablet, and desktop screen widths and confirming the panel, its
header, messages, chips, and input all remain fully visible, legible, and
usable at each size, using the same dark theme and accent styling as the
rest of the app.

**Acceptance Scenarios**:

1. **Given** the application's existing dark theme (dark background, cyan
   and emerald accents, glowing background effects, blurred translucent
   surfaces, and subtle borders), **When** the assistant panel is rendered,
   **Then** it visually matches that theme rather than introducing a
   different color scheme or style.
2. **Given** a small (mobile-width) screen, **When** the assistant is
   opened, **Then** the panel resizes/adapts so its header, messages, chips,
   and input are all reachable without horizontal scrolling or clipped
   content.
3. **Given** a long conversation with many messages, **When** new messages
   are added, **Then** the message list scrolls within its own area without
   resizing or disrupting the rest of the page.

---

### Edge Cases

- What happens when the user activates send while the assistant is still
  responding to a previous message? → The system MUST NOT submit the new
  message until the in-flight response is resolved, and MUST make clear
  (via the status indicator) that the assistant is busy, so messages are
  never processed out of order.
- What happens when the assistant fails to produce a reply (e.g., a
  connection problem)? → The conversation MUST show a clear, friendly
  indication that something went wrong rather than leaving the status
  indicator showing "responding" indefinitely.
- What happens when the browser window is resized or the device is rotated
  while the assistant is open? → The panel MUST reflow to remain fully
  usable at the new size rather than becoming clipped, overlapping, or
  unusable.
- What happens when the user opens the assistant, closes it, and reopens it
  in the same visit? → The prior conversation for that session MUST still
  be visible rather than being silently cleared.
- What happens when the assistant panel is open and the user interacts with
  the dashboard underneath (if reachable)? → The assistant MUST NOT cause
  the dashboard to change state, reload, or lose data as a side effect of
  being open.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST display a persistent floating control, with a
  distinct AI/sparkle icon and an "Ask AI" label, on the task dashboard for
  signed-in users.
- **FR-002**: Activating the floating control MUST open a chat panel that
  slides in from the right edge of the screen using a smooth transition,
  rather than appearing or disappearing instantly.
- **FR-003**: The chat panel MUST visually match the application's existing
  dark theme: a dark background, cyan and emerald accent colors, a soft
  glowing background effect, blurred/translucent panel surfaces, and
  subtle, low-contrast borders.
- **FR-004**: The chat panel MUST display a header containing the
  assistant's name ("Ask AI"), a visual status indicator, and a close
  control.
- **FR-005**: The system MUST render every message in the conversation as a
  distinct bubble, with the user's own messages visually distinguishable
  from the assistant's replies at a glance.
- **FR-006**: The system MUST provide a text input and a send control for
  composing new messages, and MUST NOT submit an empty or whitespace-only
  message.
- **FR-007**: The system MUST offer suggestion chips — at minimum "Add a
  task," "Show pending tasks," and "Complete a task" — visible when a
  conversation has no messages yet.
- **FR-008**: Activating a suggestion chip MUST send its associated request
  into the conversation the same way a typed-and-sent message would,
  without requiring an additional confirmation step.
- **FR-009**: The chat panel's close control MUST close the panel and MUST
  leave the underlying task dashboard's layout, data, and state completely
  unaffected.
- **FR-010**: The floating control and chat panel MUST remain fully usable
  and visually correct across mobile, tablet, and desktop screen widths,
  reflowing as needed rather than clipping or overflowing.
- **FR-011**: The system MUST visibly indicate when the assistant is in the
  process of responding, and MUST NOT leave the user without feedback while
  a reply is pending.
- **FR-012**: The system MUST prevent a new message from being submitted
  while a previous message's response is still pending, to avoid
  out-of-order exchanges.
- **FR-013**: The message conversation area MUST scroll independently of
  the rest of the page as messages accumulate, without resizing or
  disrupting the dashboard behind it.
- **FR-014**: The assistant panel's open/close, message-composition, and
  suggestion-chip behavior MUST function on their own — verifiably, even
  before it is connected to a live natural-language answering capability —
  so the interaction shell can be demonstrated and tested independently of
  which system ultimately supplies the assistant's answers.
- **FR-015**: The way the assistant's replies are produced MUST be
  swappable (e.g., to connect a live AI answering capability later) without
  requiring any change to how the panel opens, closes, lays out messages,
  or accepts input.
- **FR-016**: Reopening the assistant within the same visit (after closing
  it) MUST preserve the conversation that was already in progress, rather
  than starting over.

### Key Entities

- **Widget Message**: A single displayed turn in the assistant panel's
  conversation — who it's from (the user or the assistant), its text
  content, and its order in the conversation. This is the presentation-
  level record the panel renders; it is distinct from any longer-term,
  database-persisted conversation history defined by the assistant's
  underlying answering capability.
- **Suggestion**: A predefined quick-start prompt shown as a chip — a short
  label (e.g., "Add a task") and the request it sends when activated.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of the time, opening or closing the assistant panel
  leaves the task dashboard's layout, data, and state completely
  unaffected.
- **SC-002**: A first-time user can start a conversation with the assistant
  using only a suggestion chip — no typing required — in under 5 seconds
  from noticing the floating control.
- **SC-003**: The assistant panel, its header, messages, chips, and input
  all remain fully visible and usable, with no overlapping or clipped
  elements, at common mobile, tablet, and desktop screen widths.
- **SC-004**: Users can correctly identify which messages are their own and
  which are the assistant's at a glance, in 100% of rendered conversations.
- **SC-005**: The assistant visibly indicates it is "responding" within
  200ms of a message being sent, so a user is never left uncertain whether
  their message went through.
- **SC-006**: The assistant panel's visual style (colors, glow, blur,
  borders) is indistinguishable in quality and consistency from the rest of
  the application's existing theme when reviewed side-by-side with the
  dashboard.

## Assumptions

- This feature defines the assistant's presentation and interaction shell —
  the floating control, the sliding panel, its header/status/close
  affordances, message bubbles, input and send, and suggestion chips. The
  natural-language task-management behavior behind the assistant's replies
  (understanding "add a task," calling the right operation, etc.) is
  defined separately by this project's AI chatbot capability spec; until
  that capability is wired in, this widget may be demonstrated with
  placeholder or simulated replies without changing its acceptance
  criteria.
- The floating control and panel appear on the app's signed-in
  task-management screens; they are not required on public/marketing pages
  or the sign-in/sign-up screens.
- Suggestion chips send their request immediately on activation (rather
  than only pre-filling the input box), minimizing the steps needed for the
  three most common actions.
- "Reopening within the same visit" means the browser tab/session has not
  been closed or fully reloaded; surviving a full page reload or a new
  browser session is governed by the separate AI chatbot capability's
  conversation-persistence behavior, not by this feature.
- Exact spacing, iconography, and animation timing are left to visual
  design judgment, provided the result follows the existing application's
  established dark theme, accent colors, glow/blur treatment, and border
  style.
- This feature does not change the visual design, layout, or behavior of
  the existing task dashboard itself in any way — it only adds a new,
  independent overlay control and panel.
