import logging

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.recommendation import Recommendation
from app.models.resume_analysis import ResumeAnalysis
from app.services.groq_service import GroqService, LLMError
from app.prompts.recommendation_prompt import RECOMMENDATION_PROMPT

logger = logging.getLogger(__name__)


class RecommendationService:

    @staticmethod
    def generate(db:Session,resume_id:int):
        analysis=(db.query(ResumeAnalysis).filter(ResumeAnalysis.resume_id == resume_id).first())
        if analysis is None:
            raise HTTPException(status_code=404, detail="Resume analysis not found; analyze the resume first")

        jobs = db.query(Job).all()

        recommendation=[]
        last_error: LLMError | None = None

        for j in jobs:
            prompt = RECOMMENDATION_PROMPT.format(
                candidate=analysis.raw_response,
                job={
                    "title":j.title or "Software Developer",
                    "company":j.company or "TCS",
                    "description":j.description or "Give me jobs according to my title and company",
                }
            )
            # One bad LLM response should not discard the jobs already scored.
            try:
                result = GroqService.generate_json(prompt)
                recommeded = Recommendation(
                    resume_id=resume_id,
                    job_id=j.id,
                    match_score=int(result["match_score"]),
                    matched_skills=result["matched_skills"],
                    missing_skills=result["missing_skills"],
                    reason=result["reason"],
                )
            except LLMError as e:
                logger.warning("Skipping job %s for resume %s: %s", j.id, resume_id, e)
                last_error = e
                continue
            except (KeyError, TypeError, ValueError) as e:
                logger.warning("Skipping job %s for resume %s: malformed LLM result (%r)", j.id, resume_id, e)
                last_error = LLMError(f"Malformed LLM result for job {j.id}: {e!r}")
                continue

            db.add(recommeded)
            recommendation.append(recommeded)

        db.commit()

        # Every job failed: surface the provider error (mapped to 502) rather than an empty list.
        if jobs and not recommendation and last_error is not None:
            raise last_error

        return recommendation
