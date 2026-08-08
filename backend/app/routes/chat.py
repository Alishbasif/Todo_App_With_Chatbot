"""Chat REST route — contracts/chat-api.md.

Thin route handler only — resolves dependencies (DB session, verified user
identity) and delegates to `app.services.chat_service` (Constitution III).
Reuses `verify_path_user_matches_token` exactly like the tasks API, so the
same 401/404 isolation semantics apply here (US3, FR-006, FR-007).
"""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.security import verify_path_user_matches_token
from app.db.session import get_session
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import chat_service

router = APIRouter(prefix="/api/{user_id}/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def send_chat_message(
    payload: ChatRequest,
    user_id: str = Depends(verify_path_user_matches_token),
    session: Session = Depends(get_session),
) -> ChatResponse:
    """POST /api/{user_id}/chat — send a message and get the assistant's reply."""
    result = await chat_service.send_message(
        session,
        user_id=user_id,
        conversation_id=payload.conversation_id,
        message=payload.message,
    )
    return ChatResponse(
        conversation_id=result.conversation_id,
        response=result.response,
        tool_calls=result.tool_calls,
    )
