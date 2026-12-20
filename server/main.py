from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.routers import api_router
from app.services.groq_service import LLMError
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(
    title="AI JOB ASSISTANT",
    version="1.0",
    description="AI JOB ASSISTANT",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(api_router)


@app.exception_handler(LLMError)
async def llm_error_handler(request: Request, exc: LLMError):
    # Upstream LLM provider failure: 502 with the reason, instead of an opaque 500.
    return JSONResponse(status_code=502, content={"detail": str(exc)[:1000]})

@app.get("/")
async def root():
    return {"message": "Hello World"}

