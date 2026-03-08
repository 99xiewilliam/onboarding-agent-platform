from sqlalchemy.orm import Session

from app.db.models import LearningPlan, LearningTask, ProgressEvent, User


class LearnerService:
    def get_current_plan(self, db: Session, user: User) -> dict:
        plan = (
            db.query(LearningPlan)
            .filter(
                LearningPlan.organization_id == user.organization_id,
                LearningPlan.status == "published",
            )
            .order_by(LearningPlan.updated_at.desc())
            .first()
        )
        if not plan:
            return {"plan": None, "tasks": []}

        tasks = (
            db.query(LearningTask)
            .filter(LearningTask.plan_id == plan.id)
            .order_by(LearningTask.order_index.asc())
            .all()
        )

        events = (
            db.query(ProgressEvent)
            .filter(ProgressEvent.user_id == user.id)
            .order_by(ProgressEvent.created_at.desc())
            .limit(200)
            .all()
        )

        return {
            "plan": {
                "id": plan.id,
                "name": plan.name,
                "description": plan.description,
                "status": plan.status,
                "language": plan.language,
            },
            "tasks": [
                {
                    "id": task.id,
                    "phase_index": task.phase_index,
                    "task_type": task.task_type,
                    "title": task.title,
                    "detail": task.detail,
                    "order_index": task.order_index,
                }
                for task in tasks
            ],
            "recent_events": [
                {
                    "event_type": event.event_type,
                    "payload": event.payload,
                    "created_at": event.created_at.isoformat(),
                }
                for event in events
            ],
        }
