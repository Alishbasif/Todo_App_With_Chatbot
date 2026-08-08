"""Integration test for spec.md US2 — View My Tasks Through Conversation."""

from fastapi.testclient import TestClient

from tests.conftest import FakeAgentTurns, auth_headers


def test_view_all_tasks(client: TestClient, fake_agent_turn: FakeAgentTurns) -> None:
    fake_agent_turn.queue(
        final_output="You have 2 tasks: Buy groceries (pending), Call mom (completed).",
        tool_calls=[
            {
                "tool": "list_tasks",
                "arguments": {"status": "all"},
                "result": [
                    {"id": 1, "title": "Buy groceries", "completed": False},
                    {"id": 2, "title": "Call mom", "completed": True},
                ],
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "show me all my tasks"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    body = response.json()
    assert "Buy groceries" in body["response"]
    assert "Call mom" in body["response"]


def test_view_pending_only(client: TestClient, fake_agent_turn: FakeAgentTurns) -> None:
    fake_agent_turn.queue(
        final_output="Pending: Buy groceries.",
        tool_calls=[{"tool": "list_tasks", "arguments": {"status": "pending"}, "result": []}],
    )

    response = client.post(
        "/api/user-1/chat", json={"message": "what's pending?"}, headers=auth_headers("user-1")
    )

    assert response.json()["tool_calls"][0]["arguments"]["status"] == "pending"


def test_view_completed_only(client: TestClient, fake_agent_turn: FakeAgentTurns) -> None:
    fake_agent_turn.queue(
        final_output="Completed: Call mom.",
        tool_calls=[{"tool": "list_tasks", "arguments": {"status": "completed"}, "result": []}],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "what have I completed?"},
        headers=auth_headers("user-1"),
    )

    assert response.json()["tool_calls"][0]["arguments"]["status"] == "completed"


def test_view_tasks_when_none_exist_says_so_clearly(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    """US2 Scenario 3: no tasks yet -> clear statement, not an error or blank reply."""
    fake_agent_turn.queue(final_output="You don't have any tasks yet!")

    response = client.post(
        "/api/user-1/chat", json={"message": "show me my tasks"}, headers=auth_headers("user-1")
    )

    assert response.status_code == 200
    assert response.json()["response"] == "You don't have any tasks yet!"
