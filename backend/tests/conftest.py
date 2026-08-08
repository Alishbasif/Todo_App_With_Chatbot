"""Shared pytest fixtures for contract and integration tests.

Test database: only one real Neon Postgres database is available in this
environment (no separate test branch, no local Docker Postgres) — see
research.md's "dedicated test database" decision, adapted here. Each test
runs inside its own DB-level transaction that is rolled back at teardown, so
no test data is ever permanently persisted to the real database.

Auth: no live Better Auth service exists yet (a separate, not-yet-built
feature), so tests mint their own valid JWTs directly with the same
BETTER_AUTH_SECRET the app verifies against.
"""

from collections.abc import Generator

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import get_settings
from app.db.session import engine, get_session
from app.main import app
from app.services import chat_service

_settings = get_settings()


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """A Session bound to a transaction that is always rolled back."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """A TestClient whose DB dependency is overridden to use the rolled-back session."""

    def _get_session_override() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_session] = _get_session_override
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_session, None)


def make_token(user_id: str) -> str:
    """Mint a valid HS256 JWT for `user_id`, signed with the test BETTER_AUTH_SECRET."""
    return jwt.encode(
        {"sub": user_id}, _settings.better_auth_secret, algorithm=_settings.jwt_algorithm
    )


def auth_headers(user_id: str) -> dict[str, str]:
    """Authorization header for `user_id`."""
    return {"Authorization": f"Bearer {make_token(user_id)}"}


class FakeAgentTurns:
    """Test double for `chat_service._run_agent` (research.md R7/R12).

    Lets a test script one `AgentTurnResult` per call (or repeat the last
    one indefinitely) without ever touching the real Agents SDK, Gemini, or
    a live network call. Every call's `(user_id, agent_input)` is recorded
    so tests can assert on what history/user_id chat_service actually
    passed through (e.g. multi-turn context, US7).
    """

    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []
        self._queue: list[chat_service.AgentTurnResult] = []

    def queue(self, *, final_output: str, tool_calls: list[dict] | None = None) -> None:
        self._queue.append(
            chat_service.AgentTurnResult(final_output=final_output, tool_calls=tool_calls or [])
        )

    async def __call__(self, user_id: str, agent_input: list[dict]) -> chat_service.AgentTurnResult:
        self.calls.append({"user_id": user_id, "agent_input": agent_input})
        if self._queue:
            return self._queue.pop(0)
        return chat_service.AgentTurnResult(final_output="OK", tool_calls=[])


@pytest.fixture
def fake_agent_turn(monkeypatch: pytest.MonkeyPatch) -> FakeAgentTurns:
    """Replace `chat_service._run_agent` with a controllable, recording fake."""
    fake = FakeAgentTurns()
    monkeypatch.setattr(chat_service, "_run_agent", fake)
    return fake
