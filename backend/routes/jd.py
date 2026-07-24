import os
import shutil
import uuid
from pathlib import Path
from fastapi import APIRouter, File, HTTPException, UploadFile
from database import get_connection
from resume_parse import extract_text

router = APIRouter(tags=["job_descriptions"])

UPLOAD_FOLDER = Path(__file__).resolve().parents[1] / "uploads" / "job_descriptions"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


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

    with filepath.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    jd_text = extract_text(filepath)

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            INSERT INTO job_descriptions
            (
                file_name,
                file_path,
                jd_text
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            RETURNING id;
            """,
            (
                file.filename,
                str(filepath),
                jd_text
            )
        )

        jd_id = cur.fetchone()[0]
    return {
        "message": "Jobdescription uploaded successfully.",
        "resume_id": jd_id
    }


@router.get("/job_description/{jd_id}")
def get_job_description(jd_id: int):

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute(
            """
            SELECT
                id,
                file_name,
                file_path,
                jd_text,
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
        "created_at": row[4]
    }


@router.get("/jds")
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


@router.delete("/job_description/jd_id")
def delete_resume(jd_id: int):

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
            DELETE FROM resumes
            WHERE id=%s;
            """,
            (jd_id,)
        )

    if filepath and os.path.exists(filepath):
        os.remove(filepath)

    return {
        "message": "JD deleted successfully."
    }
