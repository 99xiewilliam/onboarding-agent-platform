from sqlalchemy.orm import Session

from app.db.models import Assessment, AssessmentResult, ProgressEvent, User


class AssessmentService:
    def submit(self, db: Session, assessment_id: int, user: User, answers: dict) -> dict:
        assessment = (
            db.query(Assessment)
            .filter(Assessment.id == assessment_id, Assessment.organization_id == user.organization_id)
            .first()
        )
        if not assessment:
            raise ValueError("Assessment not found")

        answer_key = assessment.answer_key or {}
        total = max(len(answer_key), 1)
        correct = 0
        for key, expected in answer_key.items():
            if str(answers.get(key, "")).strip().lower() == str(expected).strip().lower():
                correct += 1

        score = round(100.0 * correct / total, 2)
        result = AssessmentResult(
            organization_id=user.organization_id,
            assessment_id=assessment_id,
            user_id=user.id,
            answers=answers,
            score=score,
        )
        db.add(result)
        db.add(
            ProgressEvent(
                organization_id=user.organization_id,
                user_id=user.id,
                event_type="assessment_submitted",
                payload={"assessment_id": assessment_id, "score": score},
            )
        )
        db.commit()

        return {"assessment_id": assessment_id, "score": score}
