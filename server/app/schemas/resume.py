from datetime import datetime
from pydantic import BaseModel

class ResumeResponse(BaseModel):
    id: int
    filename: str
    created_at: datetime

class RecommendationResponse(BaseModel):
    id: int
    resume_id: int
    job_id: int
    match_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    reason: str
