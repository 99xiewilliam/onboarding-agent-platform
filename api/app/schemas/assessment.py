from pydantic import BaseModel


class AssessmentSubmitRequest(BaseModel):
    answers: dict
