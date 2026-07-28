from fastapi import APIRouter,Depends
from app.database.db import get_db
from sqlalchemy.orm import Session

from app.services.recommendation_service import RecommendationService

router = APIRouter()

@router.post("/{resume_id}")
async def recommend_jobs(resume_id: int, db: Session = Depends(get_db)):
    return RecommendationService.generate(db,resume_id)