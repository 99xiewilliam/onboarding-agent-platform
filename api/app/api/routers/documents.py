from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.models import User
from app.db.session import get_db
from app.schemas.document import DocumentItem, DocumentStatusResponse
from app.services.document_service import DocumentService


router = APIRouter(prefix="/documents", tags=["documents"])
service = DocumentService()


@router.post("/upload", response_model=DocumentItem)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    return service.upload(db, file, current_user)


@router.get("", response_model=list[DocumentItem])
def list_documents(db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    return service.list_documents(db, current_user.organization_id)


@router.get("/trash", response_model=list[DocumentItem])
def list_trash_documents(db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    return service.list_trash(db, current_user.organization_id)


@router.post("/{document_id}/ingest")
def ingest_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    doc = service.get_status(db, current_user.organization_id, document_id)
    background_tasks.add_task(service.ingest_document, doc.id)
    return {"document_id": doc.id, "status": "accepted"}


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
def document_status(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    doc = service.get_status(db, current_user.organization_id, document_id)
    return DocumentStatusResponse(id=doc.id, ingest_status=doc.ingest_status, ingest_error=doc.ingest_error)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    service.soft_delete(db, current_user.organization_id, document_id, current_user.id)
    return None


@router.post("/{document_id}/restore", response_model=DocumentItem)
def restore_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    return service.restore(db, current_user.organization_id, document_id)


@router.delete("/{document_id}/purge", status_code=204)
def purge_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    service.purge(db, current_user.organization_id, document_id)
    return None
