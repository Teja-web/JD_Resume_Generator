import os
import shutil
import uuid
import logging
from pathlib import Path
from fastapi import APIRouter, File, HTTPException, UploadFile
from psycopg.types.json import Jsonb
from database import get_connection
from schemas import JobDescriptionDetail, JobDescriptionSummary
from services.embedding_service import get_or_create_soft_requirement_vectors
from services.groq_parser import parse_job_description
from services.resume_parse import extract_text

router = APIRouter(tags=["job_descriptions"])

UPLOAD_FOLDER = Path(__file__).resolve().parents[1] / "uploads" / "jds"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(__name__)


@router.post("/add_job_description")
async def add_job_description(file: UploadFile = File(...)):

    extension = os.path.splitext(file.filename)[1].lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are allowed."
        )

    unique_filename = f"{uuid.uuid4()}{extension}"

    filepath = UPLOAD_FOLDER / unique_filename

    try:
        with filepath.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        jd_text = extract_text(filepath)
        if not jd_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No text could be extracted from the job description.",
            )

        job_id = f"jd_{uuid.uuid4().hex[:12]}"
        requirements = parse_job_description(jd_text, job_id)

        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO job_descriptions
                (
                    file_name,
                    file_path,
                    jd_text,
                    requirements
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s
                )
                RETURNING id;
                """,
                (
                    file.filename,
                    str(filepath),
                    jd_text,
                    Jsonb(requirements.model_dump(mode="json")),
                )
            )

            jd_id = cur.fetchone()[0]
    except Exception:
        if filepath.exists():
            filepath.unlink()
        raise

    soft_requirements = [
        requirement.model_dump()
        for requirement in requirements.requirements
        if requirement.type == "soft"
    ]
    try:
        get_or_create_soft_requirement_vectors(jd_id, soft_requirements)
    except Exception:
        # Hard matching and the JD upload remain available. Matching retries
        # soft-requirement embedding generation lazily.
        logger.exception(
            "Could not precompute soft requirement embeddings for JD %s",
            jd_id,
        )

    return {
        "message": "Job description uploaded successfully.",
        "jd_id": jd_id
    }

@router.get("/job_description/{jd_id}", response_model=JobDescriptionDetail)
def get_job_description(jd_id: int):

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            SELECT
                id,
                file_name,
                file_path,
                jd_text,
                requirements,
                created_at
            FROM job_descriptions
            WHERE id=%s;
            """,
            (jd_id,)
        )

        row = cur.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="JD not found."
        )

    return {
        "id": row[0],
        "file_name": row[1],
        "file_path": row[2],
        "jd_text": row[3],
        "requirements": row[4],
        "created_at": row[5]
    }


@router.get("/jds", response_model=list[JobDescriptionSummary])
def get_all_jds():

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            SELECT
                id,
                file_name,
                created_at
            FROM job_descriptions
            ORDER BY id DESC;
            """
        )

        rows = cur.fetchall()

    jds = []

    for row in rows:

        jds.append(
            {
                "id": row[0],
                "file_name": row[1],
                "created_at": row[2]
            }
        )

    return jds


@router.delete("/job_description/{jd_id}")
def delete_job_description(jd_id: int):

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            SELECT file_path
            FROM job_descriptions
            WHERE id=%s;
            """,
            (jd_id,)
        )

        row = cur.fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="JD not found."
            )

        filepath = row[0]

        cur.execute(
            """
            DELETE FROM job_descriptions
            WHERE id=%s;
            """,
            (jd_id,)
        )

    if filepath and os.path.exists(filepath):
        os.remove(filepath)

    return {
        "message": "JD deleted successfully."
    }
