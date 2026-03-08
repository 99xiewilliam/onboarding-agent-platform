from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DocumentItem(BaseModel):
    id: int
    file_name: str
    file_type: str
    file_size: int
    ingest_status: str
    version: int
    ingest_error: Optional[str] = None
    ingest_cancel_requested: bool = False
    is_deleted: bool = False
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentStatusResponse(BaseModel):
    id: int
    ingest_status: str
    ingest_error: Optional[str] = None
