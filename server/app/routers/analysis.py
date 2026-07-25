from fastapi import APIRouter, HTTPException,Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.resume import Resume
from app.services.analysis_service import AnalysisService


router = APIRouter()


@router.post("/{resume_id}")
def analyze_resume(resume_id:int,db:Session=Depends(get_db)):
    resume = db.get(Resume,resume_id)

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    analysis = AnalysisService.analyze_resume(db,resume)

    return analysis