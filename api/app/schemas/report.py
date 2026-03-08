from pydantic import BaseModel


class ProgressSnapshot(BaseModel):
    total_events: int
    completed_tasks: int
    avg_assessment_score: float
