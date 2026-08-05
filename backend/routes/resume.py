from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from schemas import (
    MessageResponse,
    JDResumeMatchRequest,
    JDResumeMatchResponse,
    OptimizedResume,
    ResumeDetail,
    ResumeOptimizationRequest,
    ResumeSummary,
    ResumeUploadResponse,
)
from services.resume_service import (
    InvalidResumeError,
    delete_resume,
    generate_optimized_resume_docx,
    generate_optimized_resume_pdf,
    get_resume,
    list_resumes,
    optimize_resume,
    match_resumes_to_job_description,
    process_resume_upload,
)
from services.resume_renderer import ResumeRenderError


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


@router.post(
    "/optimize_resume",
    response_model=OptimizedResume,
    response_model_exclude_none=True,
    response_model_exclude_defaults=True,
)
def optimize_resume_for_job(request: ResumeOptimizationRequest):
    try:
        return optimize_resume(request.resume_id, request.job_descrption_id)
    except InvalidResumeError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/jd_resume_match", response_model=JDResumeMatchResponse)
def jd_resume_match(request: JDResumeMatchRequest):
    try:
        return match_resumes_to_job_description(
            request.job_descrption_id,
            request.top_k,
        )
    except InvalidResumeError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/optimize_resume/{resume_id}/{job_descrption_id}/pdf")
def download_optimized_resume_pdf(resume_id: int, job_descrption_id: int):
    try:
        pdf_path = generate_optimized_resume_pdf(
            resume_id,
            job_descrption_id,
        )
    except InvalidResumeError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ResumeRenderError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename="optimized_resume.pdf",
    )


@router.get("/optimize_resume/{resume_id}/{job_descrption_id}/docx")
def download_optimized_resume_docx(resume_id: int, job_descrption_id: int):
    try:
        docx_path = generate_optimized_resume_docx(
            resume_id,
            job_descrption_id,
        )
    except InvalidResumeError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ResumeRenderError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return FileResponse(
        path=docx_path,
        media_type=(
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ),
        filename="optimized_resume.docx",
    )


@router.delete("/resume/{resume_id}", response_model=MessageResponse)
def delete_resume_by_id(resume_id: int):
    if not delete_resume(resume_id):
        raise HTTPException(status_code=404, detail="Resume not found.")
    return {"message": "Resume deleted successfully."}
