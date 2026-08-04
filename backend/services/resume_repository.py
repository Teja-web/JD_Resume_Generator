from pathlib import Path
from pgvector import Vector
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


def get_cached_resume_embeddings(
    resume_id: int,
    content_hash: str,
    embedding_model: str,
) -> list[dict] | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT chunk_text, embedding
            FROM resume_requirement_embeddings
            WHERE resume_id = %s
              AND content_hash = %s
              AND embedding_model = %s
            ORDER BY chunk_index;
            """,
            (resume_id, content_hash, embedding_model),
        )
        rows = cur.fetchall()

    if not rows:
        return None
    return [
        {"text": row[0], "embedding": row[1].to_list()}
        for row in rows
    ]


def replace_resume_embeddings(
    resume_id: int,
    content_hash: str,
    embedding_model: str,
    chunks: list[dict],
) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "DELETE FROM resume_requirement_embeddings WHERE resume_id = %s;",
            (resume_id,),
        )
        if chunks:
            cur.executemany(
                """
                INSERT INTO resume_requirement_embeddings
                    (resume_id, chunk_index, chunk_text, embedding,
                     embedding_model, content_hash)
                VALUES (%s, %s, %s, %s, %s, %s);
                """,
                [
                    (
                        resume_id,
                        index,
                        chunk["text"],
                        Vector(chunk["embedding"]),
                        embedding_model,
                        content_hash,
                    )
                    for index, chunk in enumerate(chunks)
                ],
            )


def get_cached_job_requirement_embeddings(
    job_description_id: int,
    content_hash: str,
    embedding_model: str,
) -> list[dict] | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT canonical_name, source_text, embedding
            FROM job_soft_requirement_embeddings
            WHERE job_description_id = %s
              AND content_hash = %s
              AND embedding_model = %s
            ORDER BY requirement_index;
            """,
            (job_description_id, content_hash, embedding_model),
        )
        rows = cur.fetchall()

    if not rows:
        return None
    return [
        {
            "canonical_name": row[0],
            "source_text": row[1],
            "embedding": row[2].to_list(),
        }
        for row in rows
    ]


def replace_job_requirement_embeddings(
    job_description_id: int,
    content_hash: str,
    embedding_model: str,
    requirements: list[dict],
) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM job_soft_requirement_embeddings
            WHERE job_description_id = %s;
            """,
            (job_description_id,),
        )
        if requirements:
            cur.executemany(
                """
                INSERT INTO job_soft_requirement_embeddings
                    (job_description_id, requirement_index, canonical_name,
                     source_text, embedding, embedding_model, content_hash)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
                """,
                [
                    (
                        job_description_id,
                        index,
                        requirement["canonical_name"],
                        requirement["source_text"],
                        Vector(requirement["embedding"]),
                        embedding_model,
                        content_hash,
                    )
                    for index, requirement in enumerate(requirements)
                ],
            )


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
                   r.number_of_companies, r.years_of_experience, r."match", u.name,
                   r.user_id, r.masked_text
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
                   r.number_of_companies, r.years_of_experience, r."match", u.name,
                   r.user_id, r.masked_text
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
        "masked_text": row[13],
    }
