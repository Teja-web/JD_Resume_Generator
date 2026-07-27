import os
import shutil
import uuid
from pathlib import Path
from typing import BinaryIO

from config import BASE_DIR, UPLOAD_FOLDER
from schemas import ResumeUploadResponse
from services.experience_calculator import calculate_years_of_experience
from services.groq_parser import parse_optimized_resume, parse_resume
from services.pii_masking import mask_pii
from services.regex_extractor import extract_personal_details
from services.resume_parse import extract_text
from services.resume_repository import (
    delete_resume as delete_resume_record,
    get_job_description_text,
    get_resume as get_resume_record,
    get_resume_source,
    link_resume_to_job_description,
    list_resumes as list_resume_records,
    save_resume,
)


class InvalidResumeError(ValueError):
    pass


def process_resume_upload(
    file_name: str | None,
    file_object: BinaryIO,
) -> ResumeUploadResponse:
    if not file_name:
        raise InvalidResumeError("A resume filename is required")

    original_name = Path(file_name).name
    extension = Path(original_name).suffix.lower()
    if extension not in {".pdf", ".docx"}:
        raise InvalidResumeError("Only PDF and DOCX files are allowed")

    upload_root = Path(UPLOAD_FOLDER or "uploads")
    if not upload_root.is_absolute():
        upload_root = BASE_DIR / upload_root
    upload_directory = upload_root / "resumes"
    upload_directory.mkdir(parents=True, exist_ok=True)

    file_path = upload_directory / f"{uuid.uuid4()}{extension}"

    try:
        with file_path.open("wb") as output:
            shutil.copyfileobj(file_object, output)

        resume_text = extract_text(file_path)
        if not resume_text.strip():
            raise InvalidResumeError("No text could be extracted from the resume")

        details = extract_personal_details(resume_text)
        masked_text = mask_pii(resume_text, details)
        analysis = parse_resume(masked_text)
        years_of_experience = calculate_years_of_experience(
            analysis.work_experience
        )

        resume_id = save_resume(
            file_name=original_name,
            file_path=file_path,
            resume_text=resume_text,
            masked_text=masked_text,
            details=details,
            analysis=analysis,
            years_of_experience=years_of_experience,
        )
    except Exception:
        if file_path.exists():
            file_path.unlink()
        raise

    return ResumeUploadResponse(
        message="Resume uploaded successfully.",
        resume_id=resume_id,
    )


def get_resume(resume_id: int) -> dict | None:
    return get_resume_record(resume_id)


def optimize_resume(resume_id: int, job_descrption_id: int):
    source = get_resume_source(resume_id)
    if source is None:
        raise InvalidResumeError("Resume not found or has no extracted text")

    job_description = get_job_description_text(job_descrption_id)
    if job_description is None:
        raise InvalidResumeError("Job description not found or has no extracted text")

    _, user_id, masked_text = source
    analysis = parse_optimized_resume(masked_text, job_description)

    link_resume_to_job_description(
        resume_id=resume_id,
        user_id=user_id,
        job_descrption_id=job_descrption_id,
        optimized_resume=analysis,
    )

    return analysis


def list_resumes() -> list[dict]:
    return list_resume_records()


def delete_resume(resume_id: int) -> bool:
    file_path = delete_resume_record(resume_id)
    if file_path and os.path.exists(file_path):
        os.remove(file_path)
    return file_path is not None
