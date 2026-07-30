from fastapi import FastAPI
from app.routers import api_router
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(
    title="AI JOB ASSISTANT",
    version="1.0",
    description="AI JOB ASSISTANT",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(api_router)

@app.get("/")
async def root():
    return {"message": "Hello World"}

