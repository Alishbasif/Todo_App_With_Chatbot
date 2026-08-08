"""Conversation/Message persistence layer.

The only layer that touches Conversation/Message rows directly. Every
function is scoped by `user_id` — a `conversation_id` that exists but
belongs to a different user is treated identically to a nonexistent one
(FR-008, US3), mirroring `app.repositories.task_repository`'s isolation
convention.
"""

from datetime import UTC, datetime

from sqlmodel import Session, select

from app.db.models import Conversation, Message


def get_or_create(
    session: Session, *, user_id: str, conversation_id: int | None
) -> Conversation | None:
    """Return the user's conversation, creating a new one if none was given.

    Returns `None` if `conversation_id` was given but does not belong to
    `user_id` (including if it doesn't exist at all) — the caller MUST
    treat that as "not found" (FR-008), never as "create a new one".
    """
    if conversation_id is None:
        conversation = Conversation(user_id=user_id)
        session.add(conversation)
        session.commit()
        session.refresh(conversation)
        return conversation

    statement = select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user_id
    )
    return session.exec(statement).first()


def list_messages(session: Session, *, conversation_id: int) -> list[Message]:
    """Return every message in `conversation_id`, oldest first (FR-012)."""
    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    )
    return list(session.exec(statement).all())


def add_message(
    session: Session, *, conversation_id: int, user_id: str, role: str, content: str
) -> Message:
    """Persist one turn and refresh the parent conversation's `updated_at`."""
    message = Message(
        conversation_id=conversation_id, user_id=user_id, role=role, content=content
    )
    session.add(message)

    conversation = session.get(Conversation, conversation_id)
    if conversation is not None:
        conversation.updated_at = datetime.now(UTC)
        session.add(conversation)

    session.commit()
    session.refresh(message)
    return message
