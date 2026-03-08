from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.chat import (
    ChatMessageItem,
    ChatSessionSummary,
    ChatStreamRequest,
    CreateSessionRequest,
    UpdateSessionTitleRequest,
)
from app.services.chat_service import ChatService


router = APIRouter(prefix="/rag", tags=["rag"])
service = ChatService()


@router.post("/chat/stream")
def chat_stream(payload: ChatStreamRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    generator = service.stream_chat(
        db=db,
        user=current_user,
        message=payload.message,
        display_message=payload.display_message,
        session_id=payload.session_id,
        language=payload.language,
    )
    return StreamingResponse(generator, media_type="text/event-stream")


@router.get("/sessions", response_model=list[ChatSessionSummary])
def list_sessions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    sessions = service.list_sessions(db, current_user)
    return [ChatSessionSummary.model_validate(item) for item in sessions]


@router.post("/sessions", response_model=ChatSessionSummary)
def create_session(
    payload: CreateSessionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    created = service.create_session(db, current_user, payload.title)
    summary = {
        "id": created.id,
        "title": created.title,
        "created_at": created.created_at,
        "last_message_preview": "",
        "message_count": 0,
    }
    return ChatSessionSummary.model_validate(summary)


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageItem])
def get_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    messages = service.get_session_messages(db, current_user, session_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return [ChatMessageItem.model_validate(message) for message in messages]


@router.post("/sessions/{session_id}/title", response_model=ChatSessionSummary)
def update_session_title(
    session_id: int,
    payload: UpdateSessionTitleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updated = service.update_session_title(db, current_user, session_id, payload.title)
    if not updated:
        raise HTTPException(status_code=404, detail="Session not found")
    summary = {
        "id": updated.id,
        "title": updated.title,
        "created_at": updated.created_at,
        "last_message_preview": "",
        "message_count": len(service.get_session_messages(db, current_user, updated.id) or []),
    }
    return ChatSessionSummary.model_validate(summary)


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deleted = service.delete_session(db, current_user, session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    return None
