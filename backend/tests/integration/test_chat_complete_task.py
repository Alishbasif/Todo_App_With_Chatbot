"""Integration test for spec.md US4 — Mark a Task Complete Through Conversation."""

from fastapi.testclient import TestClient

from tests.conftest import FakeAgentTurns, auth_headers


def test_complete_task_by_number_confirms_by_name(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(
        final_output="Marked \"Call mom\" as complete!",
        tool_calls=[
            {
                "tool": "complete_task",
                "arguments": {"task_id": 3},
                "result": {"task_id": 3, "status": "completed", "title": "Call mom"},
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "Mark task 3 as complete"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    assert "Call mom" in response.json()["response"]


def test_complete_task_indirect_phrasing(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(final_output='Nice work — marked "Buy groceries" as done!')

    response = client.post(
        "/api/user-1/chat",
        json={"message": "I finished the groceries"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200


def test_complete_task_not_found_reports_clearly(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(
        final_output="I couldn't find that task.",
        tool_calls=[
            {
                "tool": "complete_task",
                "arguments": {"task_id": 999},
                "result": {"status": "not_found", "task_id": 999},
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "mark task 999 complete"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    assert "couldn't find" in response.json()["response"].lower()
