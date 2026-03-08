from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_learner
from app.db.models import User
from app.db.session import get_db
from app.schemas.assignment import AssignmentSubmitRequest
from app.services.assignment_service import AssignmentService


router = APIRouter(prefix="/assignments", tags=["assignments"])
service = AssignmentService()


@router.post("/{assignment_id}/submit")
def submit_assignment(
    assignment_id: int,
    payload: AssignmentSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_learner),
):
    try:
        return service.submit(db, assignment_id, current_user, payload.content)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
