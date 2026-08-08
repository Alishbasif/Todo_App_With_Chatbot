"""Integration test for spec.md US1 — Add a Task Through Conversation.

Uses `fake_agent_turn` to simulate the agent's decision to call `add_task`
(research.md R7) — this test verifies chat_service's persistence/response
plumbing around that decision, not the LLM's own reasoning.
"""

from fastapi.testclient import TestClient

from tests.conftest import FakeAgentTurns, auth_headers


def test_add_task_via_conversation_confirms_by_name(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(
        final_output='Added "Buy groceries" to your tasks!',
        tool_calls=[
            {
                "tool": "add_task",
                "arguments": {"title": "Buy groceries"},
                "result": {"task_id": 1, "status": "created", "title": "Buy groceries"},
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "Add a task to buy groceries"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    body = response.json()
    assert "Buy groceries" in body["response"]
    assert body["tool_calls"][0]["tool"] == "add_task"


def test_add_task_indirect_phrasing_still_recognized(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    """US1 Scenario 2: "I need to remember to pay bills" still creates a task."""
    fake_agent_turn.queue(final_output='Added "Pay bills" to your tasks!')

    response = client.post(
        "/api/user-1/chat",
        json={"message": "I need to remember to pay bills"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    assert "Pay bills" in response.json()["response"]


def test_add_task_extra_detail_becomes_description(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    """US1 Scenario 3: extra detail beyond the title becomes the description,
    not part of the title (verified via the tool_calls the agent chose)."""
    fake_agent_turn.queue(
        final_output='Added "Buy groceries" to your tasks!',
        tool_calls=[
            {
                "tool": "add_task",
                "arguments": {"title": "Buy groceries", "description": "milk, eggs, bread"},
                "result": {"task_id": 2, "status": "created", "title": "Buy groceries"},
            }
        ],
    )

    response = client.post(
        "/api/user-1/chat",
        json={"message": "buy groceries — milk, eggs, bread"},
        headers=auth_headers("user-1"),
    )

    body = response.json()
    call = body["tool_calls"][0]
    assert call["arguments"]["title"] == "Buy groceries"
    assert call["arguments"]["description"] == "milk, eggs, bread"


def test_add_task_persists_as_conversation_messages(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    """The user's message and the assistant's reply both land in history
    (FR-012), visible on the very next turn (US7 groundwork)."""
    fake_agent_turn.queue(final_output='Added "Buy groceries" to your tasks!')
    conv = client.post(
        "/api/user-1/chat",
        json={"message": "Add a task to buy groceries"},
        headers=auth_headers("user-1"),
    ).json()["conversation_id"]

    fake_agent_turn.queue(final_output="Anything else?")
    client.post(
        "/api/user-1/chat",
        json={"conversation_id": conv, "message": "thanks"},
        headers=auth_headers("user-1"),
    )

    second_call_history = fake_agent_turn.calls[1]["agent_input"]
    assert second_call_history[0] == {
        "role": "user",
        "content": "Add a task to buy groceries",
    }
    assert second_call_history[1] == {
        "role": "assistant",
        "content": 'Added "Buy groceries" to your tasks!',
    }
