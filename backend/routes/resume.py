import os
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from database import get_connection
from resume_parse import extract_text,extract_phone,extract_name,extract_email
from schemas import (
    MessageResponse,
    ResumeDetail,
    ResumeSummary,
    ResumeUploadResponse,
)

router = APIRouter(tags=["Resumes"])

UPLOAD_FOLDER = Path(__file__).resolve().parents[1] / "uploads" / "resumes"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


@router.post("/add_resume", response_model=ResumeUploadResponse)
async def add_resume(file: UploadFile = File(...)):

    extension = os.path.splitext(file.filename)[1].lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are allowed."
        )

    unique_filename = f"{uuid.uuid4()}{extension}"

    filepath = UPLOAD_FOLDER / unique_filename

    with filepath.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    resume_text = extract_text(filepath)
    username = extract_name(resume_text)
    email = extract_email(resume_text)
    phone = extract_phone(resume_text)

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            INSERT INTO users
            (
                name,
                email,
                phone
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            RETURNING U_id;
            """,
            (
                username,
                email,
                phone
            )
        )

        user_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO resumes
            (
                user_id,
                file_name,
                file_path,
                resume_text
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
                user_id,
                file.filename,
                str(filepath),
                resume_text
            )
        )

        resume_id = cur.fetchone()[0]
    return {
        "message": "Resume uploaded successfully.",
        "resume_id": resume_id
    }


@router.get("/resume/{resume_id}", response_model=ResumeDetail)
def get_resume(resume_id: int):

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            SELECT
                id,
                file_name,
                file_path,
                resume_text,
                created_at
            FROM resumes
            WHERE id=%s;
            """,
            (resume_id,)
        )

        row = cur.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found."
        )

    return {
        "id": row[0],
        "file_name": row[1],
        "file_path": row[2],
        "resume_text": row[3],
        "created_at": row[4]
    }


@router.get("/resumes", response_model=list[ResumeSummary])
def get_all_resumes():

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            SELECT
                id,
                file_name,
                created_at
            FROM resumes
            ORDER BY id DESC;
            """
        )

        rows = cur.fetchall()

    resumes = []

    for row in rows:

        resumes.append(
            {
                "id": row[0],
                "file_name": row[1],
                "created_at": row[2]
            }
        )

    return resumes


@router.delete("/resume/{resume_id}", response_model=MessageResponse)
def delete_resume(resume_id: int):

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            SELECT file_path
            FROM resumes
            WHERE id=%s;
            """,
            (resume_id,)
        )

        row = cur.fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Resume not found."
            )

        filepath = row[0]

        cur.execute(
            """
            DELETE FROM resumes
            WHERE id=%s;
            """,
            (resume_id,)
        )

    if filepath and os.path.exists(filepath):
        os.remove(filepath)

    return {
        "message": "Resume deleted successfully."
    }
