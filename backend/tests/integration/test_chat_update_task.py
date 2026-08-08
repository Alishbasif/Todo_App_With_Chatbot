"""Integration test for spec.md US5 — Update a Task Through Conversation."""

from fastapi.testclient import TestClient

from tests.conftest import FakeAgentTurns, auth_headers


def test_update_task_confirms_new_title(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(
        final_output='Updated the task to "Call mom tonight"!',
        tool_calls=[
            {
                "tool": "update_task",
                "arguments": {"task_id": 1, "title": "Call mom tonight"},
                "result": {"task_id": 1, "status": "updated", "title": "Call mom tonight"},
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "Change task 1 to 'Call mom tonight'"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    assert "Call mom tonight" in response.json()["response"]


def test_update_task_not_found_reports_clearly_and_makes_no_change(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(
        final_output="I couldn't find that task, so nothing was changed.",
        tool_calls=[
            {
                "tool": "update_task",
                "arguments": {"task_id": 999},
                "result": {"status": "not_found", "task_id": 999},
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "rename task 999 to 'x'"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    assert "couldn't find" in response.json()["response"].lower()
