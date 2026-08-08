---
id: 2
title: Phase III Constitution
stage: constitution
date: 2026-08-08
surface: agent
model: claude-sonnet-5
feature: none
branch: main
user: Alishba Asif
command: /sp.constitution
labels: [constitution, phase-3, chatbot, mcp, governance]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
 - .specify/memory/constitution.md
tests:
 - none (governance document; no automated tests apply)
---

## Prompt

Create a constitution file of phase-III

## Response snapshot

Amended `.specify/memory/constitution.md` from v1.0.0 to v1.1.0 (MINOR bump —
additive principles, no redefinition/removal of existing guarantees). The
document title changed from "Todo App — Phase II Constitution" to "Todo App —
Phase III Constitution", with an explicit note that it is cumulative: all
Phase II principles remain in force unchanged.

Changes made:
- Principle IV (Database & Authentication) expanded to add the Phase III
  `conversations` and `messages` tables and an index on
  `conversations.user_id`, alongside the existing `users`/`tasks` schema.
- Added Principle V — Conversational AI Interface (OpenAI ChatKit + Agents
  SDK): mandates ChatKit for the chat UI, Agents SDK (Agent + Runner) for AI
  logic, agent-to-MCP-tool-only access (no direct DB/business-logic calls),
  the intent→tool mapping from the spec, mandatory confirmations/graceful
  error handling, and ChatKit domain-allowlist registration before
  production use.
- Added Principle VI — MCP Tool Server & Stateless Chat Architecture:
  mandates the Official MCP SDK exposing exactly `add_task`, `list_tasks`,
  `complete_task`, `delete_task`, `update_task`; a fully stateless chat
  endpoint and MCP tools; the exact 7-step stateless request cycle from the
  spec; conversation resumability after server restart; and per-user
  isolation enforced at the MCP tool layer.
- Renamed/expanded the "Technology Stack (Phase II)" table to "Technology
  Stack (Phase II + III, Cumulative)", adding ChatKit, OpenAI Agents SDK, and
  Official MCP SDK rows.
- Extended the Development Workflow quality gate on endpoint-spec fidelity
  to also cover MCP tool contracts, and added `OPENAI_API_KEY` to the
  no-hardcoded-secrets gate.
- Verified `.specify/templates/{plan,spec,tasks}-template.md`, root
  `CLAUDE.md`, and `frontend/`, `backend/` (no CLAUDE.md present there) for
  hardcoded "Phase II" references — none found, so no propagation edits were
  required in those files.
- Prepended an updated Sync Impact Report documenting the version change,
  modified/added sections, and template propagation status.

## Outcome

- ✅ Impact: Project constitution now governs Phase III (AI chatbot via
  OpenAI ChatKit + Agents SDK + Official MCP SDK) in addition to the existing
  Phase II full-stack web app guarantees; version bumped 1.0.0 → 1.1.0.
- 🧪 Tests: None — governance document, no automated tests apply.
- 📁 Files: `.specify/memory/constitution.md` (rewritten), this PHR.
- 🔁 Next prompts: Create Phase III feature specs one by one (e.g.,
  chatbot/MCP tools, chat API, ChatKit frontend) under `specs/<feature>/`,
  each of which must pass the new Constitution Check gate (Principles V–VI)
  in `/sp.plan`.
- 🧠 Reflection: Treated this as an additive MINOR amendment rather than a
  MAJOR rewrite since no Phase II guarantee was weakened or removed — the
  chatbot layer strictly builds on top of the existing REST API, DB schema,
  and auth model.

## Evaluation notes (flywheel)

- Failure modes observed: none.
- Graders run and results (PASS/FAIL): N/A — no automated grader configured
  for constitution documents.
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): When the first Phase III feature
  spec is drafted, confirm the Constitution Check gate in its plan.md
  correctly cites Principles V and VI by name.
