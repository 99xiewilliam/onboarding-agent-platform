from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.models import LearningPlan, LearningTask, User
from app.db.session import get_db
from app.schemas.plan import (
    GeneratePlanFromDocumentsRequest,
    GeneratePlanFromDocumentsResponse,
    GeneratePlanRequest,
    LearningPlanResponse,
    LearningTaskResponse,
    PlanEvidenceResponse,
    PlanMetaResponse,
    UpdatePlanRequest,
)
from app.services.plan_service import PlanService


router = APIRouter(prefix="/plans", tags=["plans"])
service = PlanService()


def serialize_plan(db: Session, plan: LearningPlan) -> LearningPlanResponse:
    tasks = (
        db.query(LearningTask)
        .filter(LearningTask.plan_id == plan.id)
        .order_by(LearningTask.order_index.asc())
        .all()
    )
    return LearningPlanResponse(
        id=plan.id,
        name=plan.name,
        description=plan.description,
        language=plan.language,
        status=plan.status,
        generation_mode=plan.generation_mode,
        review_status=plan.review_status,
        quality_report=plan.quality_report or {},
        created_at=plan.created_at,
        tasks=[LearningTaskResponse.model_validate(task) for task in tasks],
    )


@router.post("/generate", response_model=LearningPlanResponse)
def generate_plan(payload: GeneratePlanRequest, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    plan = service.generate(db, current_user, payload.title, payload.language)
    return serialize_plan(db, plan)


@router.post("/generate-from-documents", response_model=GeneratePlanFromDocumentsResponse)
def generate_plan_from_documents(
    payload: GeneratePlanFromDocumentsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    plan, meta = service.generate_from_documents(
        db=db,
        user=current_user,
        title=payload.title,
        language=payload.language,
        employee_profile=payload.employee_profile.model_dump(),
        document_scope=payload.document_scope.model_dump() if payload.document_scope else None,
    )
    return GeneratePlanFromDocumentsResponse(
        plan=serialize_plan(db, plan),
        plan_meta=PlanMetaResponse.model_validate(meta),
    )


@router.get("", response_model=list[LearningPlanResponse])
def list_plans(db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    plans = (
        db.query(LearningPlan)
        .filter(LearningPlan.organization_id == current_user.organization_id)
        .order_by(LearningPlan.updated_at.desc())
        .all()
    )
    return [serialize_plan(db, plan) for plan in plans]


@router.put("/{plan_id}", response_model=LearningPlanResponse)
def update_plan(plan_id: int, payload: UpdatePlanRequest, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    plan = (
        db.query(LearningPlan)
        .filter(LearningPlan.id == plan_id, LearningPlan.organization_id == current_user.organization_id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    updated = service.update(db, plan, payload, current_user)
    return serialize_plan(db, updated)


@router.post("/{plan_id}/publish", response_model=LearningPlanResponse)
def publish_plan(plan_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    plan = (
        db.query(LearningPlan)
        .filter(LearningPlan.id == plan_id, LearningPlan.organization_id == current_user.organization_id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    published = service.publish(db, plan)
    return serialize_plan(db, published)


@router.get("/{plan_id}/evidence", response_model=PlanEvidenceResponse)
def get_plan_evidence(plan_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    plan = (
        db.query(LearningPlan)
        .filter(LearningPlan.id == plan_id, LearningPlan.organization_id == current_user.organization_id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return PlanEvidenceResponse(plan_id=plan_id, items=service.get_plan_evidence(db, plan))
