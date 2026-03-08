from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.models import AssessmentResult, ProgressEvent


class ReportService:
    def progress_snapshot(self, db: Session, organization_id: int) -> dict:
        total_events = db.query(func.count(ProgressEvent.id)).filter(ProgressEvent.organization_id == organization_id).scalar() or 0
        completed_tasks = (
            db.query(func.count(ProgressEvent.id))
            .filter(ProgressEvent.organization_id == organization_id, ProgressEvent.event_type.in_(["assessment_submitted", "assignment_submitted"]))
            .scalar()
            or 0
        )
        avg_score = db.query(func.avg(AssessmentResult.score)).filter(AssessmentResult.organization_id == organization_id).scalar() or 0.0
        return {
            "total_events": int(total_events),
            "completed_tasks": int(completed_tasks),
            "avg_assessment_score": round(float(avg_score), 2),
        }
