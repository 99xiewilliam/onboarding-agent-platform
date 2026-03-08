from fastapi import APIRouter

from app.api.routers import assignments, assessments, auth, documents, learner, plans, rag, reports, users


api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(documents.router)
api_router.include_router(rag.router)
api_router.include_router(plans.router)
api_router.include_router(learner.router)
api_router.include_router(assessments.router)
api_router.include_router(assignments.router)
api_router.include_router(reports.router)
