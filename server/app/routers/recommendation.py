from fastapi import APIRouter,Depends
from app.database.db import get_db
from sqlalchemy.orm import Session
from app.schemas.resume import RecommendationResponse
from app.services.recommendation_service import RecommendationService

router = APIRouter()

@router.post("/{resume_id}",response_model=list[RecommendationResponse])
async def recommend_jobs(resume_id: int, db: Session = Depends(get_db)):
    return RecommendationService.generate(db,resume_id)