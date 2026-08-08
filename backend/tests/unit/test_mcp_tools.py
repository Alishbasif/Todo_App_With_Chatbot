"""Unit tests for the 5 MCP task tools — contracts/mcp-tools.md.

No LLM involved: these call the tool functions directly. Each test uses a
fresh, uniquely-generated `user_id` and cleans up its own rows afterward,
since there is no separate test database to roll back against (matching
tests/conftest.py's documented approach for HTTP-level tests; these
lower-level tool functions bypass that fixture entirely by design — the
MCP subprocess that runs them in production has no access to it either).

Trust boundary (research.md R3): every test calls a tool with a
`user_id` argument that does NOT match the trusted `CHAT_USER_ID`
environment variable, and asserts the trusted value wins — proving a
model-supplied `user_id` can never cross a user boundary.
"""

import os
import uuid

import pytest
from sqlmodel import Session, delete

from app.db.models import Task
from app.db.session import engine
from app.mcp import tools


@pytest.fixture
def trusted_user_id(monkeypatch: pytest.MonkeyPatch) -> str:
    """Bind a fresh trusted user id into CHAT_USER_ID, as chat_service does."""
    user_id = f"mcp-test-{uuid.uuid4()}"
    monkeypatch.setenv("CHAT_USER_ID", user_id)
    yield user_id
    with Session(engine) as session:
        session.exec(delete(Task).where(Task.user_id == user_id))
        session.commit()


ATTACKER_USER_ID = "attacker-supplied-user-id"


def test_add_task_creates_task_owned_by_trusted_user(trusted_user_id: str) -> None:
    result = tools.add_task(
        user_id=ATTACKER_USER_ID, title="Buy groceries", description="Milk, eggs, bread"
    )
    assert result == {"task_id": result["task_id"], "status": "created", "title": "Buy groceries"}
    assert isinstance(result["task_id"], int)

    with Session(engine) as session:
        task = session.get(Task, result["task_id"])
        assert task is not None
        assert task.user_id == trusted_user_id
        assert task.description == "Milk, eggs, bread"


def test_list_tasks_only_returns_trusted_users_tasks(trusted_user_id: str) -> None:
    tools.add_task(user_id=ATTACKER_USER_ID, title="Task A")
    tools.add_task(user_id=ATTACKER_USER_ID, title="Task B")

    result = tools.list_tasks(user_id=ATTACKER_USER_ID, status="all")

    assert {t["title"] for t in result} == {"Task A", "Task B"}
    assert all(set(t.keys()) == {"id", "title", "completed"} for t in result)


def test_list_tasks_filters_by_status(trusted_user_id: str) -> None:
    created = tools.add_task(user_id=ATTACKER_USER_ID, title="Pending task")
    done = tools.add_task(user_id=ATTACKER_USER_ID, title="Done task")
    tools.complete_task(user_id=ATTACKER_USER_ID, task_id=done["task_id"])

    pending = tools.list_tasks(user_id=ATTACKER_USER_ID, status="pending")
    completed = tools.list_tasks(user_id=ATTACKER_USER_ID, status="completed")

    assert [t["id"] for t in pending] == [created["task_id"]]
    assert [t["id"] for t in completed] == [done["task_id"]]


def test_list_tasks_empty_returns_empty_list(trusted_user_id: str) -> None:
    assert tools.list_tasks(user_id=ATTACKER_USER_ID, status="all") == []


def test_complete_task_marks_complete(trusted_user_id: str) -> None:
    created = tools.add_task(user_id=ATTACKER_USER_ID, title="Call mom")

    result = tools.complete_task(user_id=ATTACKER_USER_ID, task_id=created["task_id"])

    assert result == {"task_id": created["task_id"], "status": "completed", "title": "Call mom"}


def test_complete_task_is_idempotent(trusted_user_id: str) -> None:
    created = tools.add_task(user_id=ATTACKER_USER_ID, title="Call mom")
    tools.complete_task(user_id=ATTACKER_USER_ID, task_id=created["task_id"])

    result = tools.complete_task(user_id=ATTACKER_USER_ID, task_id=created["task_id"])

    assert result == {"task_id": created["task_id"], "status": "completed", "title": "Call mom"}


def test_complete_task_not_found(trusted_user_id: str) -> None:
    result = tools.complete_task(user_id=ATTACKER_USER_ID, task_id=999_999_999)
    assert result == {"status": "not_found", "task_id": 999_999_999}


def test_update_task_changes_title_and_description(trusted_user_id: str) -> None:
    created = tools.add_task(user_id=ATTACKER_USER_ID, title="Buy groceries")

    result = tools.update_task(
        user_id=ATTACKER_USER_ID,
        task_id=created["task_id"],
        title="Buy groceries and fruits",
    )

    assert result == {
        "task_id": created["task_id"],
        "status": "updated",
        "title": "Buy groceries and fruits",
    }


def test_update_task_not_found(trusted_user_id: str) -> None:
    result = tools.update_task(user_id=ATTACKER_USER_ID, task_id=999_999_999, title="x")
    assert result == {"status": "not_found", "task_id": 999_999_999}


def test_delete_task_removes_it(trusted_user_id: str) -> None:
    created = tools.add_task(user_id=ATTACKER_USER_ID, title="Old task")

    result = tools.delete_task(user_id=ATTACKER_USER_ID, task_id=created["task_id"])

    assert result == {"task_id": created["task_id"], "status": "deleted", "title": "Old task"}
    assert tools.list_tasks(user_id=ATTACKER_USER_ID, status="all") == []


def test_delete_task_not_found(trusted_user_id: str) -> None:
    result = tools.delete_task(user_id=ATTACKER_USER_ID, task_id=999_999_999)
    assert result == {"status": "not_found", "task_id": 999_999_999}


def test_tools_never_touch_another_users_tasks(trusted_user_id: str) -> None:
    """A second trusted identity's tools must never see this test's tasks."""
    tools.add_task(user_id=ATTACKER_USER_ID, title="Belongs to trusted_user_id")

    other_user_id = f"mcp-test-other-{uuid.uuid4()}"
    old_env = os.environ.get("CHAT_USER_ID")
    try:
        os.environ["CHAT_USER_ID"] = other_user_id
        assert tools.list_tasks(user_id=ATTACKER_USER_ID, status="all") == []
    finally:
        if old_env is not None:
            os.environ["CHAT_USER_ID"] = old_env
        with Session(engine) as session:
            session.exec(delete(Task).where(Task.user_id == other_user_id))
            session.commit()
