import json

from pip._internal.models import candidate
from sqlalchemy.orm import Session

from app.models import recommendation
from app.models.job import Job
from app.models.recommendation import Recommendation
from app.models.resume_analysis import ResumeAnalysis
from app.routers import analysis
from app.services.groq_service import GroqService
from app.prompts.recommendation_prompt import RECOMMENDATION_PROMPT


class RecommendationService:

    @staticmethod
    def generate(db:Session,resume_id:int):
        analysis=(db.query(ResumeAnalysis).filter(ResumeAnalysis.resume_id == resume_id).first())

        jobs = db.query(Job).all()

        recommendation=[]

        for j in jobs:
            prompt = RECOMMENDATION_PROMPT.format(
                candidate=analysis.raw_response,
                job={
                    "title":j.title or "Software Developer",
                    "company":j.company or "TCS",
                    "description":j.description or "Give me jobs according to my title and company",
                }
            )
            result = GroqService.generate_json(prompt)
            recommeded = Recommendation(
                resume_id=resume_id,
                job_id=j.id,
                match_score=result["match_score"],
                matched_skills=result["matched_skills"],
                missing_skills=result["missing_skills"],
                reason=result["reason"],
            )

            db.add(recommeded)
            recommendation.append(recommeded)

        db.commit()

        return recommendation