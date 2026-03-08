from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class GeneratePlanRequest(BaseModel):
    title: str = "新员工入职训练营"
    language: str = "zh"


class EmployeeProfile(BaseModel):
    role: str = "Engineer"
    level: str = "L1"
    department: str = "Engineering"


class DocumentScope(BaseModel):
    document_ids: list[int] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class GeneratePlanFromDocumentsRequest(BaseModel):
    title: str = "新员工入职训练营"
    language: str = "zh"
    employee_profile: EmployeeProfile
    document_scope: Optional[DocumentScope] = None


class LearningTaskPayload(BaseModel):
    phase_index: int
    task_type: str
    title: str
    detail: str
    order_index: int
    task_metadata: dict[str, Any] = Field(default_factory=dict)


class UpdatePlanRequest(BaseModel):
    name: str
    description: str
    language: str = "zh"
    tasks: list[LearningTaskPayload]


class LearningTaskResponse(BaseModel):
    id: int
    phase_index: int
    task_type: str
    title: str
    detail: str
    order_index: int
    task_metadata: dict[str, Any] = Field(default_factory=dict)

    class Config:
        from_attributes = True


class LearningPlanResponse(BaseModel):
    id: int
    name: str
    description: str
    language: str
    status: str
    generation_mode: str = "manual"
    review_status: str = "approved"
    quality_report: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    tasks: list[LearningTaskResponse]

    class Config:
        from_attributes = True


class PlanMetaResponse(BaseModel):
    coverage_ratio: float
    confidence: float
    key_domains: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    summary: str


class GeneratePlanFromDocumentsResponse(BaseModel):
    plan: LearningPlanResponse
    plan_meta: PlanMetaResponse


class CitationItem(BaseModel):
    chunk_id: int
    document_id: int
    file_name: str
    title: Optional[str] = None
    source_page: Optional[int] = None
    snippet: Optional[str] = None


class PlanEvidenceItem(BaseModel):
    task_id: int
    task_title: str
    citations: list[CitationItem] = Field(default_factory=list)


class PlanEvidenceResponse(BaseModel):
    plan_id: int
    items: list[PlanEvidenceItem] = Field(default_factory=list)
