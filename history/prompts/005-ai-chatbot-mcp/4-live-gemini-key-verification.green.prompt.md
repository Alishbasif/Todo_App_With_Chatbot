---
id: 4
title: Live Gemini Key Verification
stage: green
date: 2026-08-08
surface: agent
model: claude-sonnet-5
feature: 005-ai-chatbot-mcp
branch: 005-ai-chatbot-mcp
user: Alishba Asif
command: none
labels: [phase-3, chatbot, gemini, live-verification]
links:
  spec: specs/005-ai-chatbot-mcp/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - backend/.env
 - backend/.env.example
 - backend/app/core/config.py
 - backend/app/main.py
 - specs/005-ai-chatbot-mcp/tasks.md
 - specs/005-ai-chatbot-mcp/quickstart.md
tests:
 - full backend suite re-run after changes (96 passed, 0 failed)
 - live smoke test (ad hoc, not committed) against real Gemini + real MCP + real Neon DB — multiple add_task turns succeeded before hitting the API key's free-tier daily quota
---

## Prompt

I have given you the google key in backend/.env use this i named it as open_ai_key

## Response snapshot

Read `backend/.env` and found the user had added the real Google API key
under the name `Open_AI_API_Key`. Renamed it to `GOOGLE_API_KEY` in
`backend/.env` to match the already-established convention (`config.py`'s
`google_api_key` Settings field, `.env.example`, research.md R8,
quickstart.md) rather than introducing a second naming convention for one
variable. Verified `get_settings().google_api_key` picked it up correctly.

Ran a direct OpenAI-Agents-SDK smoke test against Gemini — the configured
default model, `gemini-2.0-flash`, returned `429 RESOURCE_EXHAUSTED` with
**quota: 0/day** for this key/project (not an auth problem — listing
models via the same key returned `200`). Diagnosed by calling the native
`generateContent` REST endpoint directly across several model ids:
`gemini-2.0-flash-lite` also `0` quota, but `gemini-2.5-flash` returned a
real `200 PONG`. Switched the project's default model
(`config.py`'s `gemini_model` field, `.env`, `.env.example`) from
`gemini-2.0-flash` to `gemini-2.5-flash` to match what this key can
actually use.

Re-ran the Agents SDK smoke test with the new model — got a real `PONG`
from live Gemini through `OpenAIChatCompletionsModel`. Added
`agents.set_tracing_disabled(True)` to `app/main.py` (with a comment
explaining why: no `OPENAI_API_KEY` exists in this project on purpose, so
the SDK's default trace-export attempt was just noise).

Built an ad hoc, uncommitted live smoke-test script (scratchpad only) that
drives `POST /api/{user_id}/chat` through the real `TestClient` (no
mocking) — real MCP subprocess, real Gemini, real Neon DB — covering the
quickstart.md golden path (add, view, complete, update, delete, ambiguous
reference, resume, cross-user isolation, no-credential, empty-message).
The first several turns succeeded end-to-end (confirmed by real
`tasks`/`conversations` rows actually appearing in the database), then the
run hit a **second, more specific quota**: this Google AI Studio free-tier
key allows only **20 requests/day per model**, and each chat turn that
triggers a tool call costs 2 model calls (decide-tool, then
produce-final-reply) — so the run exhausted quota partway through.
Confirmed this is an account/billing-tier limit (documented in the error's
`quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier`), not a defect
in the implementation. Cleaned up every row the partial run created (4
tasks, 1 conversation across the two test users) and confirmed zero
leftover smoke-test data afterward.

Updated `specs/005-ai-chatbot-mcp/tasks.md` T033 from "not run" to
"partially run, real success confirmed" with the specific evidence and the
quota explanation, and added a "Free-tier quota warning" section to
quickstart.md documenting the 0/day vs 20/day finding per model and how to
list a key's available models. Re-ran the full backend suite (96 passed)
and `ruff check` (clean) after all changes to confirm nothing regressed.

## Outcome

- ✅ Impact: The one previously-unverified piece of `005-ai-chatbot-mcp` —
  an actual live call through the Gemini-via-OpenAI-Agents-SDK path — is
  now confirmed working for real, not just plausible. The env var naming
  mismatch is resolved and consistent across code/docs/`.env`/`.env.example`.
- 🧪 Tests: Full suite still 96/96 after the config/model/tracing changes;
  live smoke test confirmed real success for add_task through the full
  stack before hitting an account-level quota (not a code issue).
- 📁 Files: `backend/.env` (renamed var, added `GEMINI_MODEL`),
  `backend/.env.example`, `backend/app/core/config.py` (model default),
  `backend/app/main.py` (tracing disabled), `specs/005-ai-chatbot-mcp/
  {tasks.md, quickstart.md}` (findings documented).
- 🔁 Next prompts: Re-run the remaining quickstart.md golden-path steps
  (update, delete, ambiguous-reference, resume, isolation) once the daily
  quota resets or billing is enabled on the Google Cloud project — the
  code path is already proven; only quota is blocking full coverage today.
- 🧠 Reflection: Diagnosing "which Gemini model does this specific key
  actually have quota for" by calling the real API directly (model list +
  native generateContent per candidate model) was faster and more
  reliable than guessing from documentation, and surfaced a real
  operational constraint (20 req/day) worth documenting for whoever runs
  this next.

## Evaluation notes (flywheel)

- Failure modes observed: `gemini-2.0-flash`'s free-tier quota was 0/day
  for this key — easy to mistake for an auth failure if you only look at
  the HTTP status family (429) without reading the quota metric in the
  error body.
- Graders run and results (PASS/FAIL): full pytest suite — PASS (96/96);
  ruff — PASS; live smoke test — PARTIAL PASS (several real turns
  succeeded, run truncated by quota, zero code-level failures observed).
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): If quota keeps being a
  bottleneck for manual testing, consider adding a `--dry-run`/cassette
  mode to the ad hoc smoke script that records one full real run and
  replays it, so future manual verification doesn't re-spend quota on
  turns already proven to work.
