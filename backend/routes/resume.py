from fastapi import APIRouter, File, HTTPException, UploadFile

from schemas import MessageResponse, ResumeDetail, ResumeSummary, ResumeUploadResponse
from services.resume_service import (
    InvalidResumeError,
    delete_resume,
    get_resume,
    list_resumes,
    process_resume_upload,
)


router = APIRouter(tags=["Resumes"])


@router.post("/add_resume", response_model=ResumeUploadResponse)
def add_resume(file: UploadFile = File(...)):
    try:
        return process_resume_upload(file.filename, file.file)
    except InvalidResumeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/resume/{resume_id}", response_model=ResumeDetail)
def get_resume_by_id(resume_id: int):
    resume = get_resume(resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


@router.get("/resumes", response_model=list[ResumeSummary])
def get_all_resumes():
    return list_resumes()


@router.delete("/resume/{resume_id}", response_model=MessageResponse)
def delete_resume_by_id(resume_id: int):
    if not delete_resume(resume_id):
        raise HTTPException(status_code=404, detail="Resume not found.")
    return {"message": "Resume deleted successfully."}
