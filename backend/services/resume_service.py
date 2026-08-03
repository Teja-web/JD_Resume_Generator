import os
import shutil
import uuid
from pathlib import Path
from typing import BinaryIO

from config import BASE_DIR, UPLOAD_FOLDER
from schemas import (
    JDResumeMatchResponse,
    JobRequirements,
    ResumeMatchResult,
    ResumeUploadResponse,
)
from services.experience_calculator import calculate_years_of_experience
from services.groq_parser import parse_optimized_resume, parse_resume
from services.pii_masking import mask_pii
from services.regex_extractor import extract_personal_details
from services.resume_parse import extract_text
from services.resume_repository import (
    delete_resume as delete_resume_record,
    get_job_description_requirements,
    get_job_description_text,
    get_resume as get_resume_record,
    get_optimized_resume,
    get_resume_source,
    link_resume_to_job_description,
    list_resumes as list_resume_records,
    save_resume,
    update_resume_match,
)
from services.resume_renderer import render_resume_docx, render_resume_pdf
from services.skill_matching import (
    canonical_requirement_name,
    extract_required_skills,
    matched_skills,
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


def match_resumes_to_job_description(
    job_descrption_id: int,
) -> JDResumeMatchResponse:
    job_description = get_job_description_text(job_descrption_id)
    if job_description is None:
        raise InvalidResumeError("Job description not found or has no extracted text")

    resumes = list_resume_records()
    requirements_payload = get_job_description_requirements(job_descrption_id)

    if requirements_payload:
        return _match_resumes_with_requirements(
            job_descrption_id,
            resumes,
            JobRequirements.model_validate(requirements_payload),
        )

    known_skills = [
        skill
        for resume in resumes
        for skill in resume.get("skills", [])
    ]
    required_skills = extract_required_skills(job_description, known_skills)
    matched_counts: dict[int, int] = {}

    for resume in resumes:
        resume_matches = matched_skills(required_skills, resume.get("skills", []))
        match = "YES" if len(resume_matches) >= 3 else "NO"
        matched_counts[resume["id"]] = len(resume_matches)
        update_resume_match(resume["id"], match)

    matching_resumes = [
        ResumeMatchResult(
            id=resume["id"],
            file_name=resume["file_name"],
            match="YES" if matched_counts.get(resume["id"], 0) >= 3 else "NO",
            matched_skills=matched_counts.get(resume["id"], 0),
            skills=resume.get("skills", []),
        )
        for resume in resumes
    ]

    return JDResumeMatchResponse(
        job_descrption_id=job_descrption_id,
        required_skills=required_skills,
        threshold=3,
        matching_resumes=matching_resumes,
    )


def _match_resumes_with_requirements(
    job_descrption_id: int,
    resumes: list[dict],
    payload: JobRequirements,
) -> JDResumeMatchResponse:
    hard_requirements = [
        requirement.model_dump()
        for requirement in payload.requirements
        if requirement.type == "hard"
    ]
    soft_requirements = [
        requirement.model_dump()
        for requirement in payload.requirements
        if requirement.type == "soft"
    ]
    required_hard = [
        requirement
        for requirement in hard_requirements
        if requirement["requirement_level"] == "required"
    ]

    results: list[ResumeMatchResult] = []
    for resume in resumes:
        matched_hard = [
            requirement
            for requirement in hard_requirements
            if _requirement_matches_resume(requirement, resume)
        ]
        missing_hard = [
            requirement
            for requirement in hard_requirements
            if requirement not in matched_hard
        ]
        matched_soft = [
            requirement
            for requirement in soft_requirements
            if _requirement_matches_resume(requirement, resume)
        ]

        required_met = all(
            requirement in matched_hard for requirement in required_hard
        )
        match_score = _weighted_score(matched_hard, hard_requirements)
        soft_match_score = _weighted_score(matched_soft, soft_requirements)
        qualified = required_met
        match = "YES" if qualified else "NO"
        update_resume_match(resume["id"], match)

        results.append(
            ResumeMatchResult(
                id=resume["id"],
                file_name=resume["file_name"],
                match=match,
                matched_skills=len(matched_hard),
                skills=resume.get("skills", []),
                match_score=match_score,
                matched_requirements=[
                    requirement["canonical_name"] for requirement in matched_hard
                ],
                missing_requirements=[
                    requirement["canonical_name"] for requirement in missing_hard
                ],
                soft_match_score=soft_match_score,
            )
        )

    results.sort(key=lambda result: (-result.match_score, result.id))
    required_skills = [
        requirement["canonical_name"]
        for requirement in hard_requirements
        if requirement["category"] in {
            "programming_language",
            "framework",
            "tool",
            "platform",
        }
    ]

    return JDResumeMatchResponse(
        job_descrption_id=job_descrption_id,
        required_skills=required_skills,
        threshold=len(required_hard),
        requirements=payload.requirements,
        matching_resumes=results,
    )


def _weighted_score(matched: list[dict], all_requirements: list[dict]) -> float:
    total_weight = sum(requirement["weight"] for requirement in all_requirements)
    if not total_weight:
        return 0
    matched_weight = sum(requirement["weight"] for requirement in matched)
    return round(matched_weight / total_weight, 4)


def _requirement_matches_resume(requirement: dict, resume: dict) -> bool:
    resume_skills = {
        canonical_requirement_name(skill)
        for skill in resume.get("skills", [])
    }
    canonical_name = canonical_requirement_name(
        requirement.get("canonical_name") or requirement["name"]
    )
    skill_match = canonical_name in resume_skills

    minimum_years = requirement.get("minimum_years")
    if minimum_years is not None:
        if (resume.get("years_of_experience") or 0) < minimum_years:
            return False

    if skill_match:
        return True

    resume_text = (resume.get("resume_text") or "").lower()
    source_name = (requirement.get("name") or "").lower()
    return bool(source_name and source_name in resume_text)


def generate_optimized_resume_pdf(
    resume_id: int,
    job_descrption_id: int,
):
    optimized_resume = get_optimized_resume(resume_id, job_descrption_id)
    if optimized_resume is None:
        raise InvalidResumeError(
            "No optimized resume exists for this resume and job description"
        )

    return render_resume_pdf(
        resume_id=resume_id,
        job_description_id=job_descrption_id,
        optimized_resume=optimized_resume,
    )


def generate_optimized_resume_docx(
    resume_id: int,
    job_descrption_id: int,
):
    optimized_resume = get_optimized_resume(resume_id, job_descrption_id)
    if optimized_resume is None:
        raise InvalidResumeError(
            "No optimized resume exists for this resume and job description"
        )

    return render_resume_docx(
        resume_id=resume_id,
        job_description_id=job_descrption_id,
        optimized_resume=optimized_resume,
    )


def list_resumes() -> list[dict]:
    return list_resume_records()


def delete_resume(resume_id: int) -> bool:
    file_path = delete_resume_record(resume_id)
    if file_path and os.path.exists(file_path):
        os.remove(file_path)
    return file_path is not None
