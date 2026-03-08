from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.db.models import (
    Assignment,
    Assessment,
    Document,
    DocumentChunk,
    LearningPlan,
    LearningTask,
    PlanGenerationMode,
    PlanReviewStatus,
    PlanStatus,
    Skill,
    User,
)
from app.schemas.plan import LearningTaskPayload, UpdatePlanRequest
from app.services.planning import DocumentAnalyzer, LearningPlanner, QualityGate, TaskExecutor


class PlanService:
    def __init__(self) -> None:
        self.document_analyzer = DocumentAnalyzer()
        self.learning_planner = LearningPlanner()
        self.quality_gate = QualityGate()
        self.task_executor = TaskExecutor()

    def generate(self, db: Session, user: User, title: str, language: str) -> LearningPlan:
        return self._generate_template_plan(db, user, title, language)

    def generate_from_documents(
        self,
        db: Session,
        user: User,
        title: str,
        language: str,
        employee_profile: dict[str, str],
        document_scope: dict[str, Any] | None = None,
    ) -> tuple[LearningPlan, dict[str, Any]]:
        document_scope = document_scope or {}
        try:
            analysis = self.document_analyzer.analyze(
                db=db,
                organization_id=user.organization_id,
                document_ids=document_scope.get("document_ids") or [],
                tags=document_scope.get("tags") or [],
            )
            draft = self.learning_planner.build_plan_draft(
                title=title,
                language=language,
                employee_profile=employee_profile,
                analysis=analysis,
            )
            quality_report = self.quality_gate.evaluate(analysis=analysis, draft=draft)
            plan = self.task_executor.materialize(
                db=db,
                user=user,
                draft=draft,
                quality_report=quality_report,
            )
            plan_meta = {
                "coverage_ratio": quality_report["coverage_ratio"],
                "confidence": quality_report["confidence"],
                "key_domains": quality_report.get("key_domains", []),
                "risks": quality_report.get("risks", []),
                "summary": analysis.get("summary", quality_report.get("summary", "")),
            }
            return plan, plan_meta
        except Exception:
            fallback_plan = self._generate_template_plan(db, user, title, language)
            fallback_meta = {
                "coverage_ratio": 0.0,
                "confidence": 0.35,
                "key_domains": [],
                "risks": ["AI document-driven generation failed. Fallback template was used."],
                "summary": "Fallback template plan generated.",
            }
            return fallback_plan, fallback_meta

    def update(self, db: Session, plan: LearningPlan, payload: UpdatePlanRequest, user: User) -> LearningPlan:
        plan.name = payload.name
        plan.description = payload.description
        plan.language = payload.language
        plan.review_status = PlanReviewStatus.PENDING_REVIEW.value

        db.query(LearningTask).filter(LearningTask.plan_id == plan.id).delete()
        for task in payload.tasks:
            task_payload: LearningTaskPayload = task
            db.add(
                LearningTask(
                    organization_id=user.organization_id,
                    plan_id=plan.id,
                    phase_index=task_payload.phase_index,
                    task_type=task_payload.task_type,
                    title=task_payload.title,
                    detail=task_payload.detail,
                    order_index=task_payload.order_index,
                    task_metadata=task_payload.task_metadata or {},
                )
            )

        db.commit()
        db.refresh(plan)
        return plan

    def publish(self, db: Session, plan: LearningPlan) -> LearningPlan:
        plan.status = PlanStatus.PUBLISHED.value
        plan.review_status = PlanReviewStatus.APPROVED.value
        db.commit()
        db.refresh(plan)
        return plan

    def get_plan_evidence(self, db: Session, plan: LearningPlan) -> list[dict[str, Any]]:
        task_items: list[dict[str, Any]] = []
        tasks = (
            db.query(LearningTask)
            .filter(LearningTask.plan_id == plan.id)
            .order_by(LearningTask.order_index.asc())
            .all()
        )
        for task in tasks:
            evidence = (task.task_metadata or {}).get("evidence", [])
            citations: list[dict[str, Any]] = []
            for item in evidence[:8]:
                chunk_id = item.get("chunk_id")
                chunk = db.query(DocumentChunk).filter(DocumentChunk.id == chunk_id).first() if chunk_id else None
                if chunk:
                    document = db.query(Document).filter(Document.id == chunk.document_id).first()
                    citations.append(
                        {
                            "chunk_id": chunk.id,
                            "document_id": chunk.document_id,
                            "file_name": document.file_name if document else item.get("file_name", "unknown"),
                            "title": chunk.title or item.get("title"),
                            "source_page": chunk.source_page,
                            "snippet": (chunk.text or "")[:220],
                        }
                    )
                    continue
                citations.append(
                    {
                        "chunk_id": int(item.get("chunk_id") or 0),
                        "document_id": int(item.get("document_id") or 0),
                        "file_name": item.get("file_name", "unknown"),
                        "title": item.get("title"),
                        "source_page": item.get("source_page"),
                        "snippet": item.get("snippet"),
                    }
                )
            task_items.append({"task_id": task.id, "task_title": task.title, "citations": citations})
        return task_items

    def _generate_template_plan(self, db: Session, user: User, title: str, language: str) -> LearningPlan:
        skills = (
            db.query(Skill)
            .filter(Skill.organization_id == user.organization_id)
            .order_by(Skill.created_at.desc())
            .limit(9)
            .all()
        )

        plan = LearningPlan(
            organization_id=user.organization_id,
            name=title,
            description="AI 自动生成的新人培训路线，可由管理员编辑。",
            language=language,
            status=PlanStatus.DRAFT.value,
            generation_mode=PlanGenerationMode.TEMPLATE.value,
            review_status=PlanReviewStatus.APPROVED.value,
            quality_report={},
            created_by=user.id,
        )
        db.add(plan)
        db.flush()

        phases = [
            (1, "reading", "制度快速导读"),
            (2, "qa", "规范问答训练"),
            (3, "practice", "代码与流程实战"),
        ]

        order_index = 1
        for phase_index, task_type, phase_title in phases:
            for skill in (skills[(phase_index - 1) * 3 : phase_index * 3] or []):
                db.add(
                    LearningTask(
                        organization_id=user.organization_id,
                        plan_id=plan.id,
                        phase_index=phase_index,
                        task_type=task_type,
                        title=f"{phase_title} - {skill.name}",
                        detail=f"围绕 {skill.name} 学习：{skill.description}",
                        order_index=order_index,
                        task_metadata={},
                    )
                )
                order_index += 1

        if order_index == 1:
            db.add(
                LearningTask(
                    organization_id=user.organization_id,
                    plan_id=plan.id,
                    phase_index=1,
                    task_type="reading",
                    title="阅读公司规章制度",
                    detail="先理解组织结构、编码规范和沟通流程。",
                    order_index=1,
                    task_metadata={},
                )
            )

        db.add(
            Assessment(
                organization_id=user.organization_id,
                plan_id=plan.id,
                title=f"{title} - Phase Quiz",
                questions=[
                    {"id": "q1", "question": "What is the first thing to do before pushing code?"},
                    {"id": "q2", "question": "Which channel should be used for blocker escalation?"},
                ],
                answer_key={"q1": "read coding standards", "q2": "team lead channel"},
            )
        )
        db.add(
            Assignment(
                organization_id=user.organization_id,
                plan_id=plan.id,
                title=f"{title} - Practice Assignment",
                instructions="Write a short implementation plan following company coding and review standards.",
            )
        )

        db.commit()
        db.refresh(plan)
        return plan
