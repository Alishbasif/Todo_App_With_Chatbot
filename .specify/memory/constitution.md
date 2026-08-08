
<!--
Sync Impact Report
==================
Version change: 1.0.0 → 1.1.0

Modified principles:
- IV. Database & Authentication: Neon PostgreSQL via SQLModel + Better Auth/JWT
  — schema expanded to include the Phase III `conversations` and `messages`
  tables alongside the existing `users`/`tasks` tables (additive, no prior
  guarantee removed or redefined).

Added sections:
- V. Conversational AI Interface (OpenAI ChatKit + Agents SDK)
- VI. MCP Tool Server & Stateless Chat Architecture
- Technology Stack table renamed to "Technology Stack (Phase II + III,
  Cumulative)" and expanded with ChatKit, OpenAI Agents SDK, and Official
  MCP SDK rows.

Removed sections: none — all Phase II principles remain in force unchanged
except the additive schema note in Principle IV described above.

Templates requiring updates:
- ✅ .specify/templates/plan-template.md — "Constitution Check" gate reads
  this file dynamically; no hardcoded principle names to update.
- ✅ .specify/templates/spec-template.md — generic, technology-agnostic; no
  edit needed.
- ✅ .specify/templates/tasks-template.md — generic, technology-agnostic; no
  edit needed.
- ✅ CLAUDE.md (root) — already generic re: SDD/PHR/ADR workflow, consistent
  with Principle I; no edit needed.
- ⚠ specs/<phase-3-feature>/plan.md files (not yet created) — future Phase
  III plans MUST run the Constitution Check gate against this file,
  including the new MCP/Agents/Stateless-Chat principles.

Follow-up TODOs: none. No placeholders deferred in this amendment.
-->

# Todo App — Phase III Constitution

This constitution is cumulative: all Phase II principles ratified in v1.0.0
remain in force unchanged unless explicitly amended below. Phase III adds the
conversational AI chatbot layer on top of the existing full-stack web
application — it does not replace or relax any Phase II guarantee.

## Core Principles

### I. Spec-Driven Development (NON-NEGOTIABLE)

Every feature — Phase II or Phase III — MUST be defined by a Markdown
specification under `specs/<feature-name>/spec.md` — including user stories
and acceptance criteria — before any implementation work begins. Claude Code,
guided by Spec-Kit Plus, MUST generate the implementation from that
specification; application code MUST NOT be hand-written. When generated
output is incorrect or incomplete, the specification MUST be refined and
regenerated rather than manually patched. Every prompt that drives planning or
implementation MUST result in a Prompt History Record (PHR) under
`history/prompts/`, and every architecturally significant decision MUST be
offered to the user as an ADR suggestion — an ADR MUST NOT be created without
explicit user consent.

Rationale: This is the explicit, non-negotiable premise of the hackathon —
the deliverable is mastery of spec-driven development with Claude Code and
Spec-Kit Plus, not hand-authored application code.

### II. Frontend: Responsive Next.js App Router UI

The frontend MUST be built with Next.js 16+ using the App Router and
TypeScript. It MUST implement all 5 Basic Level features — Add Task, Delete
Task, Update Task, View Task List, Mark as Complete — as a responsive UI that
works on mobile, tablet, and desktop breakpoints. All backend calls MUST be
routed through a single centralized API client (equivalent to `/lib/api.ts`);
components and pages MUST NOT call `fetch`/`axios` directly. Server
Components MUST be the default; Client Components are permitted only where
interactivity requires them (forms, toggles, dialogs). Styling MUST use
Tailwind CSS utility classes — inline styles and unnecessary custom CSS are
prohibited. The frontend MUST integrate Better Auth for user signup/signin
and MUST attach the Better Auth–issued JWT as an `Authorization: Bearer
<token>` header on every API request.

Rationale: Matches the Phase II specification's frontend requirements
verbatim and aligns with this repository's `frontend-agent` and
`Frontend-skills` conventions.

### III. Backend: FastAPI REST API with Enforced User Isolation

The backend MUST be built with Python FastAPI and MUST expose exactly the
following REST endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/{user_id}/tasks` | List all tasks |
| POST | `/api/{user_id}/tasks` | Create a new task |
| GET | `/api/{user_id}/tasks/{id}` | Get task details |
| PUT | `/api/{user_id}/tasks/{id}` | Update a task |
| DELETE | `/api/{user_id}/tasks/{id}` | Delete a task |
| PATCH | `/api/{user_id}/tasks/{id}/complete` | Toggle completion |

Every endpoint MUST require a valid JWT in the `Authorization: Bearer
<token>` header, verified against the shared `BETTER_AUTH_SECRET`. Requests
without a valid token MUST receive `401 Unauthorized`. The backend MUST
decode the token to obtain the authenticated user's identity and MUST reject
or refuse to serve any request where the `{user_id}` path parameter does not
match that identity — every database query MUST be scoped to the
authenticated user's own data. Business logic MUST be separated from route
handlers (routes → services → repositories), and errors MUST be surfaced via
`HTTPException` with consistent, non-leaking error responses.

Rationale: Matches the Phase II specification's "Securing the REST API"
section verbatim and aligns with this repository's `fastapi-backend-agent`
and `auth-agent` conventions.

### IV. Database & Authentication: Neon PostgreSQL via SQLModel + Better Auth/JWT

All persistent data MUST live in Neon Serverless PostgreSQL and MUST be
accessed exclusively through SQLModel. The schema MUST match the governing
specifications exactly:

- `users` (managed by Better Auth): `id` (string, PK), `email` (string,
  unique), `name` (string), `created_at` (timestamp)
- `tasks`: `id` (integer, PK), `user_id` (string, FK → `users.id`), `title`
  (string, NOT NULL), `description` (text, nullable), `completed` (boolean,
  default `false`), `created_at` (timestamp), `updated_at` (timestamp)
- `conversations` (Phase III): `id` (integer, PK), `user_id` (string, FK →
  `users.id`), `created_at` (timestamp), `updated_at` (timestamp)
- `messages` (Phase III): `id` (integer, PK), `conversation_id` (integer, FK
  → `conversations.id`), `user_id` (string, FK → `users.id`), `role` (string:
  `"user"` | `"assistant"`), `content` (text), `created_at` (timestamp)

Indexes MUST exist on `tasks.user_id`, `tasks.completed`, and
`conversations.user_id`. Authentication MUST be implemented with Better Auth
on the frontend issuing JWTs, and the identical `BETTER_AUTH_SECRET` MUST be
configured via environment variable in both the frontend and backend
services — it MUST NOT be hardcoded anywhere in source. Every schema change
MUST ship as a migration; migrations MUST be small, deterministic, MUST
preserve existing data, and MUST NOT edit a previously executed migration.

Rationale: Matches the Phase II specification's "Database Schema" section and
the Phase III specification's "Database Models" section verbatim, and aligns
with this repository's `database-agent` and `Auth-skills` conventions.

### V. Conversational AI Interface (OpenAI ChatKit + Agents SDK)

The chatbot frontend MUST be built with OpenAI ChatKit and MUST provide a
conversational interface for all 5 Basic Level task features (Add, Delete,
Update, View, Mark Complete) via natural language. The backend AI logic MUST
be implemented with the OpenAI Agents SDK (Agent + Runner); the agent MUST
NOT call the database or any business logic directly — it MUST act only
through the MCP tools defined in Principle VI. Agent behavior MUST follow the
governing spec's intent-to-tool mapping (e.g., "add/create/remember" →
`add_task`; "show/list" → `list_tasks`; "done/complete/finished" →
`complete_task`; "delete/remove/cancel" → `delete_task`;
"change/update/rename" → `update_task`). Every tool invocation that mutates
state MUST be followed by a friendly, explicit confirmation in the assistant's
response, and every error (e.g., task not found) MUST be handled gracefully
and communicated to the user in natural language rather than surfaced as a
raw exception. If hosted ChatKit is used in production, the deployed frontend
domain MUST be registered in OpenAI's domain allowlist before relying on it.

Rationale: Matches the Phase III specification's "Technology Stack",
"Agent Behavior Specification", and "Natural Language Commands" sections
verbatim.

### VI. MCP Tool Server & Stateless Chat Architecture

Task operations MUST be exposed to the AI agent exclusively through an MCP
server built with the Official MCP SDK, implementing exactly the following
tools: `add_task`, `list_tasks`, `complete_task`, `delete_task`,
`update_task` — with the parameters, return shapes, and semantics defined in
the governing Phase III spec. Both the chat endpoint (`POST
/api/{user_id}/chat`) and the MCP tools themselves MUST be stateless: no
conversation or task state MAY be held in server process memory between
requests. Every chat request MUST follow this cycle exactly: (1) receive the
user message, (2) load conversation history from the database, (3) build the
full message array (history + new message), (4) persist the user message,
(5) run the agent with MCP tools attached, (6) persist the assistant
response, (7) return `conversation_id`, `response`, and `tool_calls` to the
client. A conversation MUST be resumable after a server restart using only
data persisted in the database. Every MCP tool call MUST be scoped to the
authenticated `user_id` — a tool MUST NOT read or mutate another user's
tasks under any circumstance.

Rationale: Matches the Phase III specification's "Architecture", "MCP Tools
Specification", and "Conversation Flow (Stateless Request Cycle)" sections
verbatim, and preserves the user-isolation guarantee established in
Principle III at the AI-tool layer.

## Technology Stack (Phase II + III, Cumulative)

| Layer | Technology |
|---|---|
| Frontend (Task UI) | Next.js 16+ (App Router), TypeScript, Tailwind CSS |
| Frontend (Chat UI) | OpenAI ChatKit |
| Backend | Python FastAPI |
| AI Framework | OpenAI Agents SDK (Agent + Runner) |
| MCP Server | Official MCP SDK (Python) |
| ORM | SQLModel |
| Database | Neon Serverless PostgreSQL |
| Authentication | Better Auth (frontend) + JWT verification (backend) |
| Spec-Driven Tooling | Claude Code + Spec-Kit Plus |

This stack is fixed for Phases II and III. Substituting the framework, ORM,
database, authentication provider, AI framework, or MCP implementation
requires a constitution amendment under Governance below — it MUST NOT be
done silently inside a feature spec or plan.

## Development Workflow & Quality Gates

- Every feature MUST progress through `/sp.specify` → `/sp.plan` →
  `/sp.tasks` → `/sp.implement`, in that order, before code is considered
  mergeable.
- Every feature's spec, plan, and tasks files MUST live under
  `specs/<feature-name>/`, and every implementation prompt MUST be recorded
  as a PHR under `history/prompts/<feature-name>/`.
- Every REST endpoint's method/path/request/response shape and every MCP
  tool's name/parameters/return shape MUST match its governing spec exactly;
  a deviation MUST first be reflected as a spec update, not implemented ad
  hoc.
- Every user-facing change (task UI or chat UI) MUST be exercised against its
  golden path and relevant edge cases before being reported complete; UI and
  chatbot changes MUST be verified interactively (browser session / live chat
  turn) where feasible.
- No hardcoded secrets, API keys, or credentials — including
  `OPENAI_API_KEY` — are permitted anywhere in source; all secrets MUST be
  read from environment variables (`.env`, documented in `README.md`).
- Changes MUST use the smallest viable diff — implementation MUST NOT
  refactor or modify code unrelated to the active spec/task.

## Governance

This constitution supersedes all other project conventions for Phases II and
III. Amending it requires:

1. A documented rationale for the change, recorded in the amendment's PHR
   and, where architecturally significant, an ADR.
2. A version bump following semantic versioning:
   - **MAJOR** — backward-incompatible principle removal or redefinition
     (e.g., dropping Better Auth, replacing FastAPI, changing the REST or MCP
     contract shape).
   - **MINOR** — a new principle or materially expanded guidance added
     (e.g., this amendment's Phase III chatbot/MCP principles).
   - **PATCH** — clarifications, wording fixes, or non-semantic refinements.
3. Propagation of the change across `.specify/templates/plan-template.md`,
   `.specify/templates/spec-template.md`, `.specify/templates/tasks-template.md`,
   and any dependent `CLAUDE.md` or `.claude/agents/*.md` files, verified in
   the same PR/commit as the amendment.

Every spec, plan, and implementation MUST be checked against these
principles before being considered complete. Any deviation from a principle
MUST be explicitly justified in the relevant spec's or plan's Complexity
Tracking section; unjustified deviations MUST be rejected and the work
returned to spec revision.

**Version**: 1.1.0 | **Ratified**: 2026-08-03 | **Last Amended**: 2026-08-08
