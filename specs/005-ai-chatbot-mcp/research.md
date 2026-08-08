# Phase 0 Research: AI-Powered Task Management Chatbot

All Technical Context items were resolvable from the Constitution's fixed
Phase III stack and this repository's existing Phase II conventions — no
`NEEDS CLARIFICATION` markers remained in the plan's Technical Context.
This file records the non-obvious engineering decisions still required to
implement it.

## R1: How the chat frontend integrates with our backend

**Decision**: Use OpenAI ChatKit in "custom backend" mode — ChatKit renders
the conversation UI, but every message is sent to *our own*
`POST /api/{user_id}/chat` endpoint (via the existing JWT-bearing API
client), and conversation state lives in *our* `conversations`/`messages`
tables, not in an OpenAI-hosted thread.

**Rationale**: FR-012–FR-014 require conversation history to be persisted in
our own database and resumable after a restart using only that persisted
data. OpenAI-hosted conversation state would satisfy the user-facing
behavior but would move the source of truth outside our system, making
"resume after our service restarts" meaningless (the history would live on
OpenAI's infrastructure, not ours) and would conflict with Constitution
VI's stateless, database-persisted request cycle.

**Alternatives considered**:
- *Fully-hosted ChatKit + OpenAI-managed threads*: simplest to wire up, but
  rejected — conflicts with FR-012/FR-013 and Constitution VI's mandate
  that our own database is the persistence layer.
- *Hand-rolled chat UI (no ChatKit)*: rejected — Constitution Principle V
  fixes ChatKit as the required frontend technology for Phase III.

## R2: MCP server transport (how the Agent reaches the tools)

**Decision**: Run the MCP tool server in-process within the backend
codebase (`backend/app/mcp/server.py`, built with the Official MCP Python
SDK), and connect to it from the Agent over **stdio**, as a short-lived
subprocess launched fresh for each chat turn via the Agents SDK's
`MCPServerStdio` client.

**Rationale**: stdio needs no extra network port, works identically in
local dev and every future container (Phase IV/V), and a fresh subprocess
per turn trivially satisfies the "no server-held state between requests"
constraint (Constitution VI, FR-014) — there is nothing to leak between
turns because nothing survives past one. It also gives a clean place to
bind the trusted `user_id` (see R3) via the subprocess's environment,
without threading it through the MCP protocol itself.

**Alternatives considered**:
- *Streamable-HTTP MCP server mounted as a FastAPI sub-route, called via
  loopback*: viable, and worth revisiting in Phase IV/V if subprocess
  startup latency becomes a measured problem, but adds a self-referential
  network hop and a second listening surface for no benefit at hackathon
  scale.
- *Long-lived MCP server process shared across requests*: rejected for now
  — reintroduces a place where per-conversation or per-user state could
  accidentally leak across requests, which is exactly what Constitution
  VI/FR-014 rules out; the stdio-per-turn approach is simpler to reason
  about even if marginally slower.

## R3: Trust boundary for the `user_id` tool parameter

**Decision**: Every one of the 5 MCP tools keeps `user_id` in its
tool-call schema (matching the Phase III hackathon specification's
documented parameters and example payloads exactly), but the tool
**implementation ignores whatever value the model supplies** and always
substitutes the authenticated `user_id` that the chat service bound into
the MCP subprocess's environment when it started the stdio connection for
this turn.

**Rationale**: Constitution VI and FR-007/FR-008 require that *no*
conversation content can ever cause a tool to act on another user's data.
A model can misfire, be confused by conversation content, or (in a hostile
scenario) be prompt-injected into proposing a different `user_id` argument.
Since the authenticated identity is already established server-side before
the agent ever runs (via the same `get_current_user_id` dependency the
tasks API uses), there is no legitimate case where the tool should trust a
model-supplied identity over it. Keeping the parameter in the schema (rather
than removing it) preserves exact compatibility with the spec's documented
tool contracts and example inputs/outputs.

**Alternatives considered**:
- *Trust the model-supplied `user_id` directly*: rejected outright — this
  is precisely the vulnerability Principle VI exists to close.
- *Remove `user_id` from the tool schema entirely*: rejected — the
  hackathon specification's MCP Tools table documents `user_id` as part of
  each tool's contract and example payloads; silently changing the
  contract shape is a bigger deviation than accepting-and-overriding it.

## R4: Agent-to-tool wiring (package/library choice) — updated for Gemini

**Decision**: Use the `openai-agents` PyPI package (imported as `agents`)
for the `Agent`/`Runner` pair, and the `mcp` PyPI package (Official MCP
Python SDK) for the tool server, per Constitution V/VI. The agent's
`instructions` encode the intent→tool mapping and confirmation/error
behavior from spec.md's User Stories 1–7 and Edge Cases directly (e.g.,
"when the user's reference to a task by description could match more than
one task, ask which one before acting" — FR-009).

**Amendment (this implementation pass)**: The underlying model provider is
**Google Gemini**, called through Gemini's OpenAI-compatible endpoint —
**not** OpenAI's own API. The SDK/framework named by the Constitution
(OpenAI Agents SDK) is unchanged; only the model client's credentials and
base URL differ:

```python
from agents import Agent, OpenAIChatCompletionsModel
from openai import AsyncOpenAI

gemini_client = AsyncOpenAI(
    api_key=settings.google_api_key,  # GOOGLE_API_KEY
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

agent = Agent(
    name="TodoAssistant",
    instructions=AGENT_INSTRUCTIONS,
    model=OpenAIChatCompletionsModel(
        model=settings.gemini_model,  # default "gemini-2.0-flash"
        openai_client=gemini_client,
    ),
)
```

`Runner.run(agent, ...)` and the MCP server attachment (`mcp_servers=[...]`
on the `Agent`) are unaffected by this swap — the Agents SDK treats any
`OpenAIChatCompletionsModel` pointed at an OpenAI-compatible endpoint
identically regardless of the actual provider behind it.

**Rationale**: The Agents SDK and MCP SDK are the exact libraries the
Constitution names for Phase III (Principle V/VI) — that requirement is
satisfied unchanged. Which LLM provider backs the `Agent`'s `model` is not
itself constitutionally fixed (the constitution names the *framework*, not
a specific model vendor), and the Agents SDK explicitly supports this
"OpenAI-compatible third-party endpoint" pattern as a first-class
integration path. This lets the feature ship against a `GOOGLE_API_KEY`
without deviating from the mandated framework.

**Alternatives considered**:
- *Use OpenAI's own API with `OPENAI_API_KEY`*: the original R4/R8
  decision; superseded for this implementation pass per explicit
  direction to use a Google API key instead.
- *Switch frameworks entirely (e.g., `google-generativeai` SDK directly,
  bypassing `openai-agents`)*: rejected — would be a real deviation from
  Constitution V/VI's named framework, unlike the client-swap approach
  above which keeps the SDK identical.

## R5: Conversation history loading strategy

**Decision**: On every chat turn, load the full ordered message history for
that `conversation_id` from the database and pass it to the agent as prior
context, per FR-012 and the spec's Assumption that history is "retained in
full for the life of the conversation."

**Rationale**: Simplest correct implementation of the stateless 7-step
cycle; at hackathon scale, conversations are short enough that full-history
loading has no meaningful performance impact.

**Alternatives considered**: Windowing/summarizing older messages —
explicitly out of scope per spec.md's Assumptions ("long-term retention or
deletion policy beyond that is not defined by this feature"); can be
revisited later without changing this feature's contract.

## R6: Resolving ambiguous or description-based task references

**Decision**: No new "search" or "find" tool is added. The agent's
instructions direct it to call `list_tasks` first when a user refers to a
task by description rather than number, and to ask a clarifying question
(via its natural-language reply, not a tool call) if more than one of the
user's own tasks could reasonably match — never to guess (FR-009, US6
Scenario 2).

**Rationale**: Constitution VI fixes the tool set at exactly 5 named tools;
adding a 6th would violate that gate. `list_tasks` already returns enough
information (title, id, status) for the model to disambiguate using
conversation reasoning alone.

**Alternatives considered**: A dedicated `find_task(query)` tool — rejected,
would exceed the fixed 5-tool set without a constitution amendment.

## R7: Automated testing strategy for an LLM-driven feature

**Decision**: Automated tests (`tests/unit/test_mcp_tools.py`,
`tests/contract/test_chat_endpoint.py`, `tests/integration/test_chat_*.py`)
exercise the MCP tool functions and the chat service's persistence/isolation
behavior deterministically, calling tool functions directly or driving the
chat endpoint with a stubbed/fake model response so results don't depend on
live model output. A documented manual smoke-test pass (quickstart.md)
covers real natural-language phrasing end-to-end against the live model,
which is what SC-004 ("≥90% of clearly-phrased requests recognized")
actually measures.

**Rationale**: Unit/contract/integration suites should be fast,
deterministic, and free — they are not the right tool for grading a live
LLM's language understanding, and doing so would make CI flaky and
expensive. The tool layer and persistence/isolation logic, which this
feature is actually responsible for getting right, are fully deterministic
and are what the automated suite covers.

**Alternatives considered**: Recording/replaying real model responses via
cassettes — a reasonable future enhancement, out of scope for this plan.

## R8: New environment variables — updated for Gemini

**Decision**: Add `GOOGLE_API_KEY` (required) and `GEMINI_MODEL` (optional,
defaults to `"gemini-2.0-flash"` in code) to `backend/.env.example` and
`backend/app/core/config.py` settings, alongside the existing
`DATABASE_URL` and `BETTER_AUTH_SECRET`. **`OPENAI_API_KEY` is deliberately
not used** in this implementation pass — per R4's amendment, the `Agent`'s
model client is configured with `GOOGLE_API_KEY` against Gemini's
OpenAI-compatible endpoint, so no OpenAI credential is ever read or
required. No new frontend environment variable is required for local
development; `NEXT_PUBLIC_OPENAI_DOMAIN_KEY` (hosted-ChatKit domain
allowlist) is deferred to Phase IV/V production deployment per Constitution
Principle V, since local `localhost` ChatKit usage does not require it, and
is further out of scope while `006-ai-chat-widget`'s frontend shell is not
yet wired to this backend.

**Rationale**: Matches Constitution's "no hardcoded secrets" gate and the
existing `.env.example` documentation convention; reflects the explicit
direction to use a Google API key in place of an OpenAI one.
