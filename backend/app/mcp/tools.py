"""MCP task tools — contracts/mcp-tools.md.

Trust boundary (research.md R3, Constitution VI): every tool below keeps
`user_id` in its parameter list to match the hackathon specification's
documented tool schema and examples exactly, but the implementation always
substitutes the trusted identity bound into this process's `CHAT_USER_ID`
environment variable by `app.services.chat_service` — a model-supplied
`user_id` argument is read (so the schema stays honest) and then ignored.

Each tool opens its own short-lived DB session (this module runs inside the
per-turn MCP subprocess spawned by `app.agents.chat_agent` — there is no
FastAPI request/session to inject) and delegates all actual data access to
`app.repositories.task_repository`, the same repository the tasks REST API
uses, so validation/isolation rules are never duplicated.
"""

import os

from sqlmodel import Session

from app.db.session import engine
from app.repositories import task_repository


def _trusted_user_id() -> str:
    """The authenticated user id bound into this process by chat_service.

    Never derived from a tool argument — see module docstring.
    """
    user_id = os.environ.get("CHAT_USER_ID")
    if not user_id:
        raise RuntimeError(
            "CHAT_USER_ID is not set — MCP tools must only run inside a "
            "subprocess spawned by app.services.chat_service"
        )
    return user_id


def add_task(user_id: str, title: str, description: str | None = None) -> dict:
    """Create a new task (US1). `user_id` is part of the schema for contract
    compliance; the trusted identity is always used instead (see module
    docstring)."""
    del user_id  # never trusted — see _trusted_user_id()
    trusted_user_id = _trusted_user_id()
    with Session(engine) as session:
        task = task_repository.create(
            session, user_id=trusted_user_id, title=title, description=description
        )
        return {"task_id": task.id, "status": "created", "title": task.title}


def list_tasks(user_id: str, status: str = "all") -> list[dict]:
    """Retrieve tasks for the trusted user (US2), optionally filtered."""
    del user_id
    trusted_user_id = _trusted_user_id()
    with Session(engine) as session:
        tasks = task_repository.list_for_user(session, user_id=trusted_user_id, status=status)
        return [{"id": task.id, "title": task.title, "completed": task.completed} for task in tasks]


def complete_task(user_id: str, task_id: int) -> dict:
    """Mark a task complete (US4). Idempotent — an already-complete task
    returns the same success shape rather than flipping back to
    incomplete (contracts/mcp-tools.md)."""
    del user_id
    trusted_user_id = _trusted_user_id()
    with Session(engine) as session:
        task = task_repository.get_by_id(session, user_id=trusted_user_id, task_id=task_id)
        if task is None:
            return {"status": "not_found", "task_id": task_id}
        if not task.completed:
            task = task_repository.toggle_complete(session, task=task)
        return {"task_id": task.id, "status": "completed", "title": task.title}


def delete_task(user_id: str, task_id: int) -> dict:
    """Remove a task (US6)."""
    del user_id
    trusted_user_id = _trusted_user_id()
    with Session(engine) as session:
        task = task_repository.get_by_id(session, user_id=trusted_user_id, task_id=task_id)
        if task is None:
            return {"status": "not_found", "task_id": task_id}
        title = task.title
        task_repository.delete(session, task=task)
        return {"task_id": task_id, "status": "deleted", "title": title}


def update_task(
    user_id: str,
    task_id: int,
    title: str | None = None,
    description: str | None = None,
) -> dict:
    """Modify a task's title and/or description (US5)."""
    del user_id
    trusted_user_id = _trusted_user_id()
    with Session(engine) as session:
        task = task_repository.get_by_id(session, user_id=trusted_user_id, task_id=task_id)
        if task is None:
            return {"status": "not_found", "task_id": task_id}
        task = task_repository.update(
            session,
            task=task,
            title=title,
            description=description,
            description_provided=description is not None,
        )
        return {"task_id": task.id, "status": "updated", "title": task.title}
