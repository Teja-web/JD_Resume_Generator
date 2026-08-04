from __future__ import annotations

import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import get_connection, initialize_database
from schemas import JobRequirements
from services.embedding_service import (
    EmbeddingUnavailableError,
    get_or_create_resume_chunks,
    get_or_create_soft_requirement_vectors,
)


def backfill_embeddings() -> None:
    initialize_database()

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, COALESCE(masked_text, resume_text, '')
            FROM resumes
            ORDER BY id;
            """
        )
        resumes = cur.fetchall()

        cur.execute(
            """
            SELECT id, requirements
            FROM job_descriptions
            WHERE requirements IS NOT NULL
            ORDER BY id;
            """
        )
        job_descriptions = cur.fetchall()

    resume_count = 0
    for resume_id, masked_text in resumes:
        if not masked_text.strip():
            continue
        get_or_create_resume_chunks(resume_id, masked_text)
        resume_count += 1

    job_count = 0
    for job_description_id, payload in job_descriptions:
        parsed = JobRequirements.model_validate(payload)
        soft_requirements = [
            requirement.model_dump()
            for requirement in parsed.requirements
            if requirement.type == "soft"
        ]
        if not soft_requirements:
            continue
        get_or_create_soft_requirement_vectors(
            job_description_id,
            soft_requirements,
        )
        job_count += 1

    print(
        f"Backfilled {resume_count} resumes and "
        f"{job_count} job descriptions."
    )


if __name__ == "__main__":
    try:
        backfill_embeddings()
    except EmbeddingUnavailableError as exc:
        raise SystemExit(str(exc)) from exc
