import os
import shutil
import uuid
import logging
from difflib import SequenceMatcher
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
from services.embedding_service import content_hash, embed_text, index_resume
from services.groq_parser import (
    normalise_job_requirement_payload,
    parse_optimized_resume,
    parse_resume,
)
from services.pii_masking import mask_pii
from services.regex_extractor import extract_personal_details
from services.resume_parse import extract_text
from services.resume_repository import (
    delete_resume as delete_resume_record,
    get_job_description_embedding,
    get_job_description_requirements,
    get_job_description_text,
    get_resume as get_resume_record,
    get_optimized_resume,
    get_resume_source,
    link_resume_to_job_description,
    list_resumes as list_resume_records,
    save_resume,
    save_job_description_embedding,
    search_best_resume_chunks_per_resume,
    search_resume_chunks,
    update_resume_match,
)
from services.resume_renderer import render_resume_docx, render_resume_pdf
from services.skill_matching import (
    canonical_requirement_name,
    extract_required_skills,
    matched_skills,
)


logger = logging.getLogger(__name__)

HARD_SCORE_WEIGHT = 0.40
SOFT_SCORE_WEIGHT = 0.35
SEMANTIC_SCORE_WEIGHT = 0.25
WHOLE_JD_CHUNKS_PER_RESUME = 3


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

    roles = sorted({item.title for item in analysis.work_experience if item.title})
    locations = sorted(
        {item.location for item in analysis.work_experience if item.location}
    )
    try:
        index_resume(
            resume_id,
            masked_text,
            {
                "graduation_year": analysis.graduation_year,
                "years_of_experience": years_of_experience,
                "roles": roles,
                "locations": locations,
            },
        )
    except Exception:
        logger.exception("Could not index resume %s", resume_id)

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
    top_k: int = 10,
) -> JDResumeMatchResponse:
    job_description = get_job_description_text(job_descrption_id)
    if job_description is None:
        raise InvalidResumeError("Job description not found or has no extracted text")

    resumes = list_resume_records()
    _ensure_resume_indexes(resumes)
    jd_embedding = _ensure_job_description_embedding(
        job_descrption_id,
        job_description,
    )
    semantic_scores = _whole_jd_semantic_scores(jd_embedding)
    requirements_payload = get_job_description_requirements(job_descrption_id)

    if requirements_payload:
        parsed_requirements = JobRequirements.model_validate(
            normalise_job_requirement_payload(requirements_payload)
        )
        if parsed_requirements.requirements:
            return _match_resumes_with_requirements(
                job_descrption_id,
                resumes,
                parsed_requirements,
                semantic_scores,
                top_k,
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
            hard_match_score=(
                round(matched_counts.get(resume["id"], 0) / len(required_skills), 4)
                if required_skills
                else 0
            ),
            semantic_score=semantic_scores.get(resume["id"], 0),
            match_score=_combined_match_score(
                (
                    matched_counts.get(resume["id"], 0) / len(required_skills)
                    if required_skills
                    else 0
                ),
                0,
                semantic_scores.get(resume["id"], 0),
            ),
        )
        for resume in resumes
    ]
    matching_resumes.sort(key=lambda result: (-result.match_score, result.id))
    matching_resumes = matching_resumes[:top_k]

    return JDResumeMatchResponse(
        job_descrption_id=job_descrption_id,
        required_skills=required_skills,
        threshold=3,
        matching_resumes=matching_resumes,
    )


def _ensure_resume_indexes(resumes: list[dict]) -> None:
    for resume in resumes:
        text = resume.get("masked_text") or resume.get("resume_text") or ""
        if not text:
            continue
        try:
            index_resume(
                resume["id"],
                text,
                {
                    "graduation_year": resume.get("graduation_year"),
                    "years_of_experience": resume.get("years_of_experience"),
                    "roles": resume.get("roles", []),
                    "locations": resume.get("locations", []),
                },
            )
        except Exception:
            logger.exception("Could not index resume %s", resume["id"])


def _ensure_job_description_embedding(
    job_descrption_id: int,
    job_description: str,
) -> list[float]:
    hash_value = content_hash(job_description)
    vector = get_job_description_embedding(job_descrption_id, hash_value)
    if vector is not None:
        return vector

    vector = embed_text(job_description)
    save_job_description_embedding(job_descrption_id, vector, hash_value)
    return vector


def _whole_jd_semantic_scores(query_vector: list[float]) -> dict[int, float]:
    rows = search_best_resume_chunks_per_resume(
        query_vector,
        chunks_per_resume=WHOLE_JD_CHUNKS_PER_RESUME,
    )
    per_resume: dict[int, list[float]] = {}
    for row in rows:
        per_resume.setdefault(row["resume_id"], []).append(
            _calibrate_similarity(row["similarity"])
        )
    return {
        resume_id: round(sum(scores) / len(scores), 4)
        for resume_id, scores in per_resume.items()
        if scores
    }


def _match_resumes_with_requirements(
    job_descrption_id: int,
    resumes: list[dict],
    payload: JobRequirements,
    semantic_scores: dict[int, float],
    top_k: int,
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
    required_soft = [
        requirement
        for requirement in soft_requirements
        if requirement["requirement_level"] == "required"
    ]
    for resume in resumes:
        update_resume_match(resume["id"], "NO")
    soft_search_results = _search_soft_requirements(
        soft_requirements,
        top_k,
    )
    results: list[ResumeMatchResult] = []
    for resume in resumes:
        hard_scores = [
            _score_hard_requirement(requirement, resume)
            for requirement in hard_requirements
        ]
        hard_match_score = _weighted_requirement_score(
            hard_scores,
            hard_requirements,
        )
        soft_scores = soft_search_results.get(
            resume["id"],
            _unscored_soft_requirements(soft_requirements),
        )
        soft_match_score = _weighted_requirement_score(
            soft_scores,
            soft_requirements,
        )
        matched_hard, missing_hard = _matched_and_missing_requirements(
            hard_requirements,
            hard_scores,
        )
        matched_soft, missing_soft = _matched_and_missing_requirements(
            soft_requirements,
            soft_scores,
        )

        if required_hard or required_soft:
            qualified = (
                not required_hard
                or _required_requirements_match(
                    hard_requirements,
                    hard_scores,
                )
            ) and (
                not required_soft
                or _required_requirements_match(
                    soft_requirements,
                    soft_scores,
                )
            )
        elif hard_requirements:
            qualified = hard_match_score >= 0.5
        elif soft_requirements:
            qualified = soft_match_score >= 0.5
        else:
            qualified = False

        semantic_score = semantic_scores.get(resume["id"], 0)
        match_score = _combined_match_score(
            hard_match_score,
            soft_match_score,
            semantic_score,
        )

        match = "YES" if qualified else "NO"
        update_resume_match(resume["id"], match)

        results.append(
            ResumeMatchResult(
                id=resume["id"],
                file_name=resume["file_name"],
                match=match,
                matched_skills=len(matched_hard) + len(matched_soft),
                skills=resume.get("skills", []),
                match_score=match_score,
                matched_requirements=[
                    requirement["canonical_name"]
                    for requirement in matched_hard + matched_soft
                ],
                missing_requirements=[
                    requirement["canonical_name"]
                    for requirement in missing_hard + missing_soft
                ],
                hard_match_score=hard_match_score,
                soft_match_score=soft_match_score,
                semantic_score=semantic_score,
                requirement_scores=hard_scores + soft_scores,
            )
        )

    results.sort(key=lambda result: (-result.match_score, result.id))
    results = results[:top_k]
    required_skills = [
        requirement["canonical_name"]
        for requirement in hard_requirements + soft_requirements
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
        threshold=_required_requirement_group_count(
            hard_requirements + soft_requirements
        ),
        requirements=payload.requirements,
        matching_resumes=results,
    )


def _combined_match_score(
    hard_score: float,
    soft_score: float,
    semantic_score: float,
) -> float:
    return round(
        hard_score * HARD_SCORE_WEIGHT
        + soft_score * SOFT_SCORE_WEIGHT
        + semantic_score * SEMANTIC_SCORE_WEIGHT,
        4,
    )


def _required_requirement_group_count(requirements: list[dict]) -> int:
    groups = {
        _requirement_group_key(requirement, index)
        for index, requirement in enumerate(requirements)
        if requirement["requirement_level"] == "required"
    }
    return len(groups)


def _weighted_requirement_score(
    scores: list[dict],
    requirements: list[dict],
) -> float:
    selected: dict[str, tuple[dict, dict]] = {}
    for index, (score, requirement) in enumerate(zip(scores, requirements)):
        group_key = _requirement_group_key(requirement, index)
        current = selected.get(group_key)
        if current is None or score["ranking_score"] > current[0]["ranking_score"]:
            selected[group_key] = (score, requirement)

    total_weight = sum(
        requirement["weight"] for _, requirement in selected.values()
    )
    if not total_weight:
        return 0
    weighted_score = sum(
        score["ranking_score"] * requirement["weight"]
        for score, requirement in selected.values()
    )
    return round(weighted_score / total_weight, 4)


def _requirement_group_key(requirement: dict, index: int) -> str:
    alternative_group = requirement.get("alternative_group")
    if alternative_group:
        return f"alternative:{alternative_group}"
    return f"single:{index}"


def _required_requirements_match(
    requirements: list[dict],
    scores: list[dict],
) -> bool:
    required_groups: dict[str, list[dict]] = {}
    for index, (requirement, score) in enumerate(zip(requirements, scores)):
        if requirement["requirement_level"] != "required":
            continue
        required_groups.setdefault(
            _requirement_group_key(requirement, index),
            [],
        ).append(score)
    return all(
        any(score["matched"] for score in group_scores)
        for group_scores in required_groups.values()
    )


def _matched_and_missing_requirements(
    requirements: list[dict],
    scores: list[dict],
) -> tuple[list[dict], list[dict]]:
    grouped: dict[str, list[tuple[dict, dict]]] = {}
    for index, (requirement, score) in enumerate(zip(requirements, scores)):
        grouped.setdefault(
            _requirement_group_key(requirement, index),
            [],
        ).append((requirement, score))

    matched: list[dict] = []
    missing: list[dict] = []
    for group in grouped.values():
        if any(score["matched"] for _, score in group):
            matched.extend(
                requirement for requirement, score in group if score["matched"]
            )
        else:
            missing.extend(requirement for requirement, _ in group)
    return matched, missing


def _score_hard_requirement(requirement: dict, resume: dict) -> dict:
    resume_skills = {
        canonical_requirement_name(skill): skill
        for skill in resume.get("skills", [])
    }
    canonical_name = canonical_requirement_name(
        requirement.get("canonical_name") or requirement["name"]
    )
    evidence_score = 0.0
    ranking_score = 0.05
    method = "no_evidence"
    evidence = None

    if requirement.get("category") == "experience":
        minimum_years = requirement.get("minimum_years")
        actual_years = max(0, resume.get("years_of_experience") or 0)
        evidence_score = (
            min(actual_years / minimum_years, 1.0) if minimum_years else 1.0
        )
        return {
            "type": "hard",
            "canonical_name": canonical_name,
            "evidence_score": round(evidence_score, 4),
            "ranking_score": round(evidence_score, 4),
            "matched": minimum_years is None or actual_years >= minimum_years,
            "method": "experience_filter",
            "evidence": f"{actual_years} years of experience",
        }

    if requirement.get("category") == "education" and requirement.get(
        "graduation_years"
    ):
        years = requirement["graduation_years"]
        actual_year = resume.get("graduation_year")
        matched = actual_year in years
        return {
            "type": "hard",
            "canonical_name": canonical_name,
            "evidence_score": 1.0 if matched else 0.0,
            "ranking_score": 1.0 if matched else 0.05,
            "matched": matched,
            "method": "graduation_year_filter",
            "evidence": str(actual_year) if actual_year else None,
        }

    metadata_field = {
        "role": "roles",
        "location": "locations",
    }.get(requirement.get("category"))
    if metadata_field:
        values = resume.get(metadata_field, [])
        matched_value = next(
            (
                value
                for value in values
                if canonical_name in canonical_requirement_name(value)
                or canonical_requirement_name(value) in canonical_name
            ),
            None,
        )
        return {
            "type": "hard",
            "canonical_name": canonical_name,
            "evidence_score": 1.0 if matched_value else 0.0,
            "ranking_score": 1.0 if matched_value else 0.05,
            "matched": bool(matched_value),
            "method": f"{requirement['category']}_filter",
            "evidence": matched_value,
        }

    if canonical_name in resume_skills:
        evidence_score = 1.0
        ranking_score = 1.0
        method = "canonical_skill"
        evidence = resume_skills[canonical_name]
    else:
        evidence = _find_text_evidence(
            requirement.get("name") or canonical_name,
            resume.get("resume_text") or "",
        )
        if not evidence and canonical_name != requirement.get("name"):
            evidence = _find_text_evidence(
                canonical_name,
                resume.get("resume_text") or "",
            )

        if evidence:
            evidence_score = 0.7
            ranking_score = 0.7
            method = "resume_text"
        elif resume_skills:
            fuzzy_name, fuzzy_ratio = max(
                (
                    (
                        skill_name,
                        SequenceMatcher(
                            None,
                            canonical_name,
                            skill_name,
                        ).ratio(),
                    )
                    for skill_name in resume_skills
                ),
                key=lambda item: item[1],
            )
            if fuzzy_ratio >= 0.45:
                evidence_score = round(fuzzy_ratio * 0.5, 4)
                ranking_score = evidence_score
                method = "fuzzy_skill"
                evidence = resume_skills[fuzzy_name]

    minimum_years = requirement.get("minimum_years")
    if minimum_years is not None:
        actual_years = max(0, resume.get("years_of_experience") or 0)
        years_score = (
            min(actual_years / minimum_years, 1.0)
            if minimum_years
            else 1.0
        )
        if evidence_score > 0:
            evidence_score = min(evidence_score, years_score)
            ranking_score = max(0.05, min(ranking_score, years_score))
        method = f"{method}+experience"

    evidence_score = round(evidence_score, 4)
    ranking_score = round(ranking_score, 4)
    return {
        "type": "hard",
        "canonical_name": canonical_name,
        "evidence_score": evidence_score,
        "ranking_score": ranking_score,
        "matched": evidence_score >= 0.7,
        "method": method,
        "evidence": evidence,
    }


def _search_soft_requirements(
    requirements: list[dict],
    top_k: int,
) -> dict[int, list[dict]]:
    if not requirements:
        return {}

    per_resume: dict[int, dict[str, dict]] = {}
    for requirement in requirements:
        query = f"{requirement['name']}. {requirement['source_text']}"
        rows = search_resume_chunks(
            embed_text(query),
            limit=max(500, top_k * 50),
        )
        canonical_name = requirement["canonical_name"]
        for row in rows:
            score = _calibrate_similarity(row["similarity"])
            current = per_resume.setdefault(row["resume_id"], {}).get(
                canonical_name
            )
            if current is None or score > current["ranking_score"]:
                per_resume[row["resume_id"]][canonical_name] = {
                    "type": "soft",
                    "canonical_name": canonical_name,
                    "evidence_score": score,
                    "ranking_score": score,
                    "matched": score >= 0.5,
                    "method": "pgvector_cosine",
                    "evidence": row["text"],
                }

    return {
        resume_id: [
            scores.get(
                requirement["canonical_name"],
                _unscored_soft_requirements([requirement])[0],
            )
            for requirement in requirements
        ]
        for resume_id, scores in per_resume.items()
    }


def _calibrate_similarity(similarity: float) -> float:
    return round(max(0.0, min(1.0, (similarity - 0.2) / 0.55)), 4)


def _unscored_soft_requirements(requirements: list[dict]) -> list[dict]:
    return [
        {
            "type": "soft",
            "canonical_name": requirement["canonical_name"],
            "evidence_score": 0,
            "ranking_score": 0,
            "matched": False,
            "method": "not_scored",
            "evidence": None,
        }
        for requirement in requirements
    ]


def _find_text_evidence(term: str, resume_text: str) -> str | None:
    lower_text = resume_text.lower()
    lower_term = term.lower().strip()
    if not lower_term:
        return None
    position = lower_text.find(lower_term)
    if position < 0:
        return None

    start = max(0, position - 120)
    end = min(len(resume_text), position + len(term) + 180)
    return " ".join(resume_text[start:end].split())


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
