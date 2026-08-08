"""Contract test for POST /api/{user_id}/chat — contracts/chat-api.md.

Uses the `fake_agent_turn` fixture (tests/conftest.py) so no live LLM call
is ever made (research.md R7).
"""

from fastapi.testclient import TestClient

from tests.conftest import FakeAgentTurns, auth_headers


def test_send_message_returns_200_with_chat_response_shape(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(
        final_output='Added "Buy groceries" to your tasks!',
        tool_calls=[
            {
                "tool": "add_task",
                "arguments": {"title": "Buy groceries"},
                "result": {"task_id": 1},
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
    assert isinstance(body["conversation_id"], int)
    assert body["response"] == 'Added "Buy groceries" to your tasks!'
    assert body["tool_calls"][0]["tool"] == "add_task"


def test_send_message_creates_new_conversation_when_none_given(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(final_output="Sure!")

    response = client.post(
        "/api/user-1/chat", json={"message": "Hello"}, headers=auth_headers("user-1")
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"] is not None


def test_send_message_continues_existing_conversation(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(final_output="First reply")
    first = client.post(
        "/api/user-1/chat", json={"message": "Hello"}, headers=auth_headers("user-1")
    ).json()

    fake_agent_turn.queue(final_output="Second reply")
    second = client.post(
        "/api/user-1/chat",
        json={"conversation_id": first["conversation_id"], "message": "Again"},
        headers=auth_headers("user-1"),
    ).json()

    assert second["conversation_id"] == first["conversation_id"]
    assert second["response"] == "Second reply"


def test_send_message_empty_returns_400(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    response = client.post(
        "/api/user-1/chat", json={"message": "   "}, headers=auth_headers("user-1")
    )
    assert response.status_code == 400
    assert "detail" in response.json()
    assert fake_agent_turn.calls == []


def test_send_message_unknown_conversation_id_returns_404(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    response = client.post(
        "/api/user-1/chat",
        json={"conversation_id": 999_999_999, "message": "Hi"},
        headers=auth_headers("user-1"),
    )
    assert response.status_code == 404


def test_send_message_without_token_returns_401(client: TestClient) -> None:
    response = client.post("/api/user-1/chat", json={"message": "Hi"})
    assert response.status_code == 401


def test_send_message_user_id_mismatch_returns_404(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    response = client.post(
        "/api/user-1/chat", json={"message": "Hi"}, headers=auth_headers("user-2")
    )
    assert response.status_code == 404
