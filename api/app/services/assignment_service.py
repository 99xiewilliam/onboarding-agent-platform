from sqlalchemy.orm import Session

from app.db.models import Assignment, AssignmentSubmission, ProgressEvent, User


class AssignmentService:
    def submit(self, db: Session, assignment_id: int, user: User, content: str) -> dict:
        assignment = (
            db.query(Assignment)
            .filter(Assignment.id == assignment_id, Assignment.organization_id == user.organization_id)
            .first()
        )
        if not assignment:
            raise ValueError("Assignment not found")

        submission = AssignmentSubmission(
            organization_id=user.organization_id,
            assignment_id=assignment_id,
            user_id=user.id,
            content=content,
        )
        db.add(submission)
        db.add(
            ProgressEvent(
                organization_id=user.organization_id,
                user_id=user.id,
                event_type="assignment_submitted",
                payload={"assignment_id": assignment_id},
            )
        )
        db.commit()
        db.refresh(submission)
        return {"submission_id": submission.id, "assignment_id": assignment_id, "status": "submitted"}
