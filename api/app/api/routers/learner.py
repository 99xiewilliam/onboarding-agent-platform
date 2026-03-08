from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_learner
from app.db.models import User
from app.db.session import get_db
from app.services.learner_service import LearnerService


router = APIRouter(prefix="/learner", tags=["learner"])
service = LearnerService()


@router.get("/plan")
def current_plan(db: Session = Depends(get_db), current_user: User = Depends(require_learner)):
    return service.get_current_plan(db, current_user)
