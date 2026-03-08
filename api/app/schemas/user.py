from pydantic import BaseModel


class UserResponse(BaseModel):
    id: int
    username: str
    full_name: str
    role: str
    language: str

    class Config:
        from_attributes = True
