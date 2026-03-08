from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.models import User
from app.db.session import get_db
from app.schemas.report import ProgressSnapshot
from app.services.report_service import ReportService


router = APIRouter(prefix="/admin/reports", tags=["reports"])
service = ReportService()


@router.get("/progress", response_model=ProgressSnapshot)
def progress_report(db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    return service.progress_snapshot(db, current_user.organization_id)
