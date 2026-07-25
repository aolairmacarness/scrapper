from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from starlette import status

from app.database.db import get_db

from app.models.resume_analysis import ResumeAnalysis
from app.services.job_service import JobService
from app.services.job_scraper import JobScraper

router = APIRouter()

@router.post("/search/{resume_id}")
def search_jobs(resume_id: int, db: Session = Depends(get_db)):

    analysis = (db.query(ResumeAnalysis).filter(ResumeAnalysis.resume_id == resume_id).first())

    if analysis is None:
        raise HTTPException(status_code=404,detail="Resume not found")

    role = (analysis.preferred_roles[0]
            if analysis.preferred_roles and len(analysis.preferred_roles) > 0
            else "Software Developer"
        )

    jobs = JobScraper.search(role)
    saved = JobService.save_jobs(db,jobs)

    return saved