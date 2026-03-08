from pydantic import BaseModel


class AssignmentSubmitRequest(BaseModel):
    content: str
