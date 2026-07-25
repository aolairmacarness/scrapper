from fastapi import FastAPI
from app.routers import api_router
app = FastAPI(
    title="AI JOB ASSISTANT",
    version="1.0",
    description="AI JOB ASSISTANT",
)

app.include_router(api_router)

@app.get("/")
async def root():
    return {"message": "Hello World"}

