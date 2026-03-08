from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class ChatStreamRequest(BaseModel):
    message: str
    display_message: Optional[str] = None
    session_id: Optional[int] = None
    language: str = "zh"


class CreateSessionRequest(BaseModel):
    title: Optional[str] = None


class UpdateSessionTitleRequest(BaseModel):
    title: str


class ChatSessionSummary(BaseModel):
    id: int
    title: str
    created_at: datetime
    last_message_preview: str
    message_count: int

    class Config:
        from_attributes = True


class ChatMessageItem(BaseModel):
    id: int
    role: str
    content: str
    citations: list[dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True
