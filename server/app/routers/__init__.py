from  fastapi import APIRouter

from app.routers.resume import router as resume_router
from app.routers.analysis import router as analysis_router

api_router = APIRouter()


api_router.include_router(resume_router,prefix="/resume", tags=["Resume"])
api_router.include_router(analysis_router,prefix="/analysis", tags=["Analysis"])


