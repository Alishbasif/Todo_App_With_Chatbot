"""Integration test for spec.md US6 — Delete a Task Through Conversation.

The ambiguous-reference scenario simulates the agent's *decision* (via
`fake_agent_turn`) to ask a clarifying question instead of calling
`delete_task` — this test verifies chat_service faithfully returns that
decision (no tool call = nothing mutated) rather than judging the LLM's
own reasoning, per research.md R7.
"""

from fastapi.testclient import TestClient

from tests.conftest import FakeAgentTurns, auth_headers


def test_delete_task_by_number_confirms_by_name(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(
        final_output='Deleted "Old task".',
        tool_calls=[
            {
                "tool": "delete_task",
                "arguments": {"task_id": 2},
                "result": {"task_id": 2, "status": "deleted", "title": "Old task"},
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat", json={"message": "Cancel task 2"}, headers=auth_headers("user-1")
    )

    assert response.status_code == 200
    assert "Old task" in response.json()["response"]


def test_delete_task_not_found(client: TestClient, fake_agent_turn: FakeAgentTurns) -> None:
    fake_agent_turn.queue(
        final_output="I couldn't find that task.",
        tool_calls=[
            {
                "tool": "delete_task",
                "arguments": {"task_id": 999},
                "result": {"status": "not_found", "task_id": 999},
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat", json={"message": "delete task 999"}, headers=auth_headers("user-1")
    )

    assert "couldn't find" in response.json()["response"].lower()


def test_ambiguous_description_asks_for_clarification_instead_of_deleting(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    """US6 Scenario 2: two tasks could match "the meeting task" -> the
    agent asks which one, with no delete_task call (nothing mutated)."""
    fake_agent_turn.queue(
        final_output='I found two tasks that might match: "Team meeting" and '
        '"Client meeting" — which one did you mean?',
        tool_calls=[],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "delete the meeting task"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["tool_calls"] == []
    assert "which one" in body["response"].lower()
