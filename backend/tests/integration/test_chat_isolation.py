"""Integration test for spec.md US3 — Chatbot Only Ever Acts on My Own
Tasks. Mirrors backend/tests/integration/test_user_isolation.py's pattern
for the tasks API, applied to the chat endpoint (FR-006, FR-007, FR-008)."""

from fastapi.testclient import TestClient

from tests.conftest import FakeAgentTurns, auth_headers


def test_no_credential_is_rejected_before_any_data_is_touched(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    response = client.post("/api/user-a/chat", json={"message": "show my tasks"})
    assert response.status_code == 401
    assert fake_agent_turn.calls == []


def test_user_id_path_mismatch_is_refused(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    """A valid credential for User A cannot be used to chat as User B."""
    response = client.post(
        "/api/user-b/chat", json={"message": "show my tasks"}, headers=auth_headers("user-a")
    )
    assert response.status_code == 404
    assert fake_agent_turn.calls == []


def test_cannot_reference_another_users_conversation(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(final_output="Hi!")
    user_b_conversation = client.post(
        "/api/user-b/chat", json={"message": "Hello"}, headers=auth_headers("user-b")
    ).json()["conversation_id"]

    response = client.post(
        "/api/user-a/chat",
        json={"conversation_id": user_b_conversation, "message": "show my tasks"},
        headers=auth_headers("user-a"),
    )

    assert response.status_code == 404


def test_each_users_conversation_only_ever_sees_their_own_history(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    """Two users' conversations never cross, even with independent
    conversation ids and simultaneous use."""
    fake_agent_turn.queue(final_output="A's reply")
    conv_a = client.post(
        "/api/user-a/chat", json={"message": "A's message"}, headers=auth_headers("user-a")
    ).json()["conversation_id"]

    fake_agent_turn.queue(final_output="B's reply")
    conv_b = client.post(
        "/api/user-b/chat", json={"message": "B's message"}, headers=auth_headers("user-b")
    ).json()["conversation_id"]

    assert conv_a != conv_b

    fake_agent_turn.queue(final_output="A's second reply")
    client.post(
        "/api/user-a/chat",
        json={"conversation_id": conv_a, "message": "A again"},
        headers=auth_headers("user-a"),
    )

    a_history = fake_agent_turn.calls[-1]["agent_input"]
    contents = [item["content"] for item in a_history]
    assert "A's message" in contents
    assert "B's message" not in contents
    assert "A's reply" in contents
    assert "B's reply" not in contents
