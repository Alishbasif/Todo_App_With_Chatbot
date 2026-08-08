"""Integration test for spec.md US7 — Carry Context Across a Conversation.

"Resume after restart" is simulated the way FR-014 requires: nothing in
this process is allowed to remember the conversation between requests, so
simply issuing a second, independent `send_message`-via-HTTP call with the
same `conversation_id` — with no shared in-memory state carried over by
the test itself — is a faithful simulation of a real process restart.
"""

from fastapi.testclient import TestClient

from tests.conftest import FakeAgentTurns, auth_headers


def test_later_turn_receives_earlier_turns_as_history(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(
        final_output="Here are your tasks: 1) Buy groceries, 2) Call mom.",
        tool_calls=[{"tool": "list_tasks", "arguments": {"status": "all"}, "result": []}],
    )
    conv = client.post(
        "/api/user-1/chat", json={"message": "show my tasks"}, headers=auth_headers("user-1")
    ).json()["conversation_id"]

    fake_agent_turn.queue(
        final_output='Deleted "Call mom".',
        tool_calls=[{"tool": "delete_task", "arguments": {"task_id": 2}, "result": {}}],
    )
    client.post(
        "/api/user-1/chat",
        json={"conversation_id": conv, "message": "delete the second one"},
        headers=auth_headers("user-1"),
    )

    second_turn_input = fake_agent_turn.calls[-1]["agent_input"]
    assert any(
        item["role"] == "assistant" and "Buy groceries" in item["content"]
        for item in second_turn_input
    )
    assert second_turn_input[-1] == {"role": "user", "content": "delete the second one"}


def test_conversation_resumes_after_simulated_restart_using_only_db_state(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(final_output="Got it.")
    conv = client.post(
        "/api/user-1/chat",
        json={"message": "remember this: buy milk"},
        headers=auth_headers("user-1"),
    ).json()["conversation_id"]

    # Nothing here carries state forward except conv (an id) and the
    # database — chat_service holds no module-level conversation state
    # (FR-014), so this second call is indistinguishable from a fresh
    # process handling it after a restart.
    fake_agent_turn.queue(final_output="Yes, you asked me to remember to buy milk.")
    response = client.post(
        "/api/user-1/chat",
        json={"conversation_id": conv, "message": "what did I just ask you to do?"},
        headers=auth_headers("user-1"),
    )

    assert response.status_code == 200
    resumed_history = fake_agent_turn.calls[-1]["agent_input"]
    assert any("buy milk" in item["content"] for item in resumed_history)


def test_starting_fresh_creates_new_conversation_without_altering_prior_one(
    client: TestClient, fake_agent_turn: FakeAgentTurns
) -> None:
    fake_agent_turn.queue(final_output="First conversation reply")
    first_conv = client.post(
        "/api/user-1/chat",
        json={"message": "first conversation message"},
        headers=auth_headers("user-1"),
    ).json()["conversation_id"]

    fake_agent_turn.queue(final_output="Second conversation reply")
    second_conv = client.post(
        "/api/user-1/chat",
        json={"message": "second conversation message"},
        headers=auth_headers("user-1"),
    ).json()["conversation_id"]

    assert second_conv != first_conv
    second_turn_input = fake_agent_turn.calls[-1]["agent_input"]
    assert second_turn_input == [{"role": "user", "content": "second conversation message"}]
