from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import (
    Assignment,
    Assessment,
    LearningPlan,
    LearningTask,
    PlanGenerationMode,
    PlanReviewStatus,
    PlanStatus,
    User,
)


class TaskExecutor:
    def materialize(self, db: Session, user: User, draft: dict, quality_report: dict) -> LearningPlan:
        plan = LearningPlan(
            organization_id=user.organization_id,
            name=draft["title"],
            description=draft["description"],
            language=draft["language"],
            status=PlanStatus.DRAFT.value,
            generation_mode=PlanGenerationMode.AI_DOC_DRIVEN.value,
            review_status=PlanReviewStatus.PENDING_REVIEW.value,
            quality_report=quality_report,
            created_by=user.id,
        )
        db.add(plan)
        db.flush()

        modules = draft.get("modules", [])
        for idx, module in enumerate(modules, start=1):
            task_detail = "\n".join(
                [
                    f"Goal: {module['goal']}",
                    f"Materials: {', '.join(module.get('materials', []))}",
                    "Tasks:",
                    *[f"- {item}" for item in module.get("tasks", [])],
                    f"Acceptance: {module['acceptance']}",
                    f"Estimated time: {module['estimated_time']} min",
                ]
            )
            db.add(
                LearningTask(
                    organization_id=user.organization_id,
                    plan_id=plan.id,
                    phase_index=idx,
                    task_type="module",
                    title=module["module_name"],
                    detail=task_detail,
                    order_index=idx,
                    task_metadata={
                        "goal": module["goal"],
                        "materials": module.get("materials", []),
                        "acceptance": module["acceptance"],
                        "estimated_time": module["estimated_time"],
                        "evidence": module.get("evidence", []),
                        "prerequisites": [],
                    },
                )
            )

            db.add(
                Assessment(
                    organization_id=user.organization_id,
                    plan_id=plan.id,
                    title=f"{module['module_name']} Quiz",
                    questions=[
                        {"id": "q1", "question": f"What is the key objective of {module['module_name']}?"},
                        {"id": "q2", "question": "Name one required action in this module."},
                    ],
                    answer_key={"q1": "core objective", "q2": "any listed required action"},
                )
            )

            db.add(
                Assignment(
                    organization_id=user.organization_id,
                    plan_id=plan.id,
                    title=f"{module['module_name']} Practice",
                    instructions=f"Provide a short implementation/practice note for module {module['module_name']}.",
                )
            )

        db.commit()
        db.refresh(plan)
        return plan
