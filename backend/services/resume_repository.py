from pathlib import Path
from psycopg.types.json import Jsonb
from database import get_connection
from schemas import PersonalDetails, ResumeAnalysis
def save_resume(
    *,
    file_name: str,
    file_path: Path,
    resume_text: str,
    details: PersonalDetails,
    analysis: ResumeAnalysis,
    years_of_experience: int,
) -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO users (name, email, phone)
            VALUES (%s, %s, %s)
            RETURNING U_id;
            """,
            (details.name, details.email, details.phone),
        )
        user_id = cur.fetchone()[0]

        cur.execute(
            """
            INSERT INTO resumes (user_id, file_name, file_path, resume_text)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
            """,
            (user_id, file_name, str(file_path), resume_text),
        )
        resume_id = cur.fetchone()[0]

        cur.execute(
            """
            UPDATE resumes
            SET skills = %s,
                companies = %s,
                graduation_year = %s,
                number_of_companies = %s,
                years_of_experience = %s
            WHERE id = %s;
            """,
            (
                Jsonb(analysis.skills),
                Jsonb(analysis.companies),
                analysis.graduation_year,
                len(analysis.companies),
                years_of_experience,
                resume_id,
            ),
        )

    return resume_id

def get_resume(resume_id: int) -> dict | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, file_name, file_path, resume_text, created_at,
                   skills, companies, graduation_year,
                   number_of_companies, years_of_experience
            FROM resumes
            WHERE id = %s;
            """,
            (resume_id,),
        )
        row = cur.fetchone()

    if row is None:
        return None

    return _resume_record(row)

def list_resumes() -> list[dict]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, file_name, file_path, resume_text, created_at,
                   skills, companies, graduation_year,
                   number_of_companies, years_of_experience
            FROM resumes
            ORDER BY id DESC;
            """
        )
        rows = cur.fetchall()

    return [_resume_record(row) for row in rows]

def delete_resume(resume_id: int) -> str | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM resumes
            WHERE id = %s
            RETURNING file_path;
            """,
            (resume_id,),
        )
        row = cur.fetchone()

    return row[0] if row else None


def _resume_record(row: tuple) -> dict:
    return {
        "id": row[0],
        "file_name": row[1],
        "file_path": row[2],
        "resume_text": row[3],
        "created_at": row[4],
        "skills": row[5] or [],
        "companies": row[6] or [],
        "graduation_year": row[7],
        "number_of_companies": row[8],
        "years_of_experience": row[9],
    }
