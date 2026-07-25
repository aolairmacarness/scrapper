from datetime import datetime
from pydantic import BaseModel

class ResumeResponse(BaseModel):
    id: int
    filename: str
    created_at: datetime