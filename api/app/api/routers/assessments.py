from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_learner
from app.db.models import User
from app.db.session import get_db
from app.schemas.assessment import AssessmentSubmitRequest
from app.services.assessment_service import AssessmentService


router = APIRouter(prefix="/assessments", tags=["assessments"])
service = AssessmentService()


@router.post("/{assessment_id}/submit")
def submit_assessment(
    assessment_id: int,
    payload: AssessmentSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_learner),
):
    try:
        return service.submit(db, assessment_id, current_user, payload.answers)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
