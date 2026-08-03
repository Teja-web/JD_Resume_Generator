from pathlib import Path
from psycopg.types.json import Jsonb
from database import get_connection
from schemas import OptimizedResume, PersonalDetails, ResumeAnalysis
def save_resume(
    *,
    file_name: str,
    file_path: Path,
    resume_text: str,
    masked_text: str,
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
            INSERT INTO resumes
                (user_id, file_name, file_path, resume_text, masked_text)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id;
            """,
            (user_id, file_name, str(file_path), resume_text, masked_text),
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


def get_resume_source(resume_id: int) -> tuple[int, int, str] | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, user_id, masked_text
            FROM resumes
            WHERE id = %s;
            """,
            (resume_id,),
        )
        row = cur.fetchone()

    if row is None or not row[2]:
        return None

    return row[0], row[1], row[2]


def get_job_description_text(job_descrption_id: int) -> str | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT jd_text
            FROM job_descriptions
            WHERE id = %s;
            """,
            (job_descrption_id,),
        )
        row = cur.fetchone()

    return row[0] if row and row[0] else None


def get_job_description_requirements(
    job_descrption_id: int,
) -> dict | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT requirements
            FROM job_descriptions
            WHERE id = %s;
            """,
            (job_descrption_id,),
        )
        row = cur.fetchone()

    return row[0] if row and row[0] else None


def update_resume_match(resume_id: int, match: str) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            'UPDATE resumes SET "match" = %s WHERE id = %s;',
            (match, resume_id),
        )


def link_resume_to_job_description(
    *,
    resume_id: int,
    user_id: int,
    job_descrption_id: int,
    optimized_resume: OptimizedResume,
) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO resume_job_descriptions
                (resume_id, user_id, job_descrption_id, optimized_resume)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (resume_id, job_descrption_id)
            DO UPDATE SET optimized_resume = EXCLUDED.optimized_resume;
            """,
            (
                resume_id,
                user_id,
                job_descrption_id,
                Jsonb(
                    optimized_resume.model_dump(
                        exclude_none=True,
                        exclude_defaults=True,
                    )
                ),
            ),
        )


def get_optimized_resume(
    resume_id: int,
    job_descrption_id: int,
) -> OptimizedResume | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT optimized_resume
            FROM resume_job_descriptions
            WHERE resume_id = %s AND job_descrption_id = %s;
            """,
            (resume_id, job_descrption_id),
        )
        row = cur.fetchone()

    if row is None or not row[0]:
        return None
    return OptimizedResume.model_validate(row[0])


def get_resume(resume_id: int) -> dict | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT r.id, r.file_name, r.file_path, r.resume_text, r.created_at,
                   r.skills, r.companies, r.graduation_year,
                   r.number_of_companies, r.years_of_experience, r."match", u.name, r.user_id
            FROM resumes r
            LEFT JOIN users u ON u.U_id = r.user_id
            WHERE r.id = %s;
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
            SELECT r.id, r.file_name, r.file_path, r.resume_text, r.created_at,
                   r.skills, r.companies, r.graduation_year,
                   r.number_of_companies, r.years_of_experience, r."match", u.name, r.user_id
            FROM resumes r
            LEFT JOIN users u ON u.U_id = r.user_id
            ORDER BY r.id DESC;
            """
        )
        rows = cur.fetchall()

    return [_resume_record(row) for row in rows]


def get_matching_resume_records() -> list[dict]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            'SELECT id, file_name, skills, "match" FROM resumes '
            'WHERE "match" = %s ORDER BY id DESC;',
            ("YES",),
        )
        rows = cur.fetchall()

    return [
        {
            "id": row[0],
            "file_name": row[1],
            "skills": row[2] or [],
            "match": row[3] or "NO",
        }
        for row in rows
    ]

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
        "match": row[10] or "NO",
        "name": row[11],
        "user_id": row[12],
    }
