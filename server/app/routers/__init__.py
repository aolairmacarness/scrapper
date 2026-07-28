from  fastapi import APIRouter

from app.routers.resume import router as resume_router
from app.routers.analysis import router as analysis_router
from app.routers.jobs import router as jobs_router

from app.routers.recommendation import router as recommendation_router

api_router = APIRouter()


api_router.include_router(resume_router,prefix="/resume", tags=["Resume"])
api_router.include_router(analysis_router,prefix="/analysis", tags=["Analysis"])
api_router.include_router(jobs_router,prefix="/job", tags=["Job"])

api_router.include_router(recommendation_router,prefix="/recommendation", tags=["Recommendation"])



