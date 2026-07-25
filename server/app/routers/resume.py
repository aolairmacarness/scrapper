from  fastapi import APIRouter,Depends,File,UploadFile,HTTPException
from sqlalchemy.orm import Session
from starlette import status

from app.database.db import get_db
from app.schemas.resume import ResumeResponse
from app.services.file_service import FileService
from app.services.resume_service import ResumeService
from app.services.parser_service import ParserService


router = APIRouter()

@router.post("/upload",response_model=ResumeResponse)
async def upload_resume(file:UploadFile = File(...),db:Session = Depends(get_db)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400,detail="Only pdf files are allowed")
    content = await file.read()

    file_path = FileService.save(file.filename,content)

    extracted_text = ParserService.extract_resume(file_path=file_path)

    resume = ResumeService.create(db=db,filename=file.filename,file_path=file_path,extracted_text=extracted_text)

    return resume
