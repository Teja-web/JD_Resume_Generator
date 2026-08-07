from pathlib import Path
from pgvector import Vector
from psycopg.types.json import Jsonb
from config import EMBEDDING_MODEL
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
    roles = sorted({item.title for item in analysis.work_experience if item.title})
    locations = sorted(
        {item.location for item in analysis.work_experience if item.location}
    )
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
                years_of_experience = %s,
                roles = %s,
                locations = %s
            WHERE id = %s;
            """,
            (
                Jsonb(analysis.skills),
                Jsonb(analysis.companies),
                analysis.graduation_year,
                len(analysis.companies),
                years_of_experience,
                Jsonb(roles),
                Jsonb(locations),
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


def get_job_description_embedding(
    job_descrption_id: int,
    hash_value: str,
) -> list[float] | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT jd_embedding
            FROM job_descriptions
            WHERE id = %s
              AND embedding_model = %s
              AND embedding_content_hash = %s;
            """,
            (job_descrption_id, EMBEDDING_MODEL, hash_value),
        )
        row = cur.fetchone()

    return row[0].to_list() if row and row[0] is not None else None


def save_job_description_embedding(
    job_descrption_id: int,
    vector: list[float],
    hash_value: str,
) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE job_descriptions
            SET jd_embedding = %s,
                embedding_model = %s,
                embedding_content_hash = %s
            WHERE id = %s;
            """,
            (
                Vector(vector),
                EMBEDDING_MODEL,
                hash_value,
                job_descrption_id,
            ),
        )


def replace_resume_chunks(
    resume_id: int,
    chunks: list[str],
    vectors: list[list[float]],
    hash_value: str,
    metadata: dict,
) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM resume_chunks WHERE resume_id = %s", (resume_id,))
        cur.executemany(
            """
            INSERT INTO resume_chunks
                (resume_id, chunk_index, chunk_text, embedding, embedding_model,
                 content_hash, graduation_year, years_of_experience, roles,
                 locations)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    resume_id,
                    index,
                    chunk,
                    Vector(vector),
                    EMBEDDING_MODEL,
                    hash_value,
                    metadata.get("graduation_year"),
                    metadata.get("years_of_experience"),
                    Jsonb(metadata.get("roles", [])),
                    Jsonb(metadata.get("locations", [])),
                )
                for index, (chunk, vector) in enumerate(zip(chunks, vectors))
            ],
        )


def resume_chunks_are_current(resume_id: int, hash_value: str) -> bool:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT EXISTS(
                SELECT 1 FROM resume_chunks
                WHERE resume_id = %s AND content_hash = %s
                  AND embedding_model = %s
            )
            """,
            (resume_id, hash_value, EMBEDDING_MODEL),
        )
        return bool(cur.fetchone()[0])


def search_resume_chunks(
    query_vector: list[float],
    *,
    limit: int,
    graduation_years: list[int] | None = None,
    minimum_experience: int | None = None,
    roles: list[str] | None = None,
    locations: list[str] | None = None,
) -> list[dict]:
    conditions = ["rc.embedding_model = %s"]
    filter_parameters: list = [EMBEDDING_MODEL]
    if graduation_years:
        conditions.append("rc.graduation_year = ANY(%s)")
        filter_parameters.append(graduation_years)
    if minimum_experience is not None:
        conditions.append("rc.years_of_experience >= %s")
        filter_parameters.append(minimum_experience)
    if roles:
        conditions.append(
            "EXISTS (SELECT 1 FROM jsonb_array_elements_text(rc.roles) value "
            "CROSS JOIN unnest(%s::text[]) filter_value "
            "WHERE lower(value) LIKE '%%' || lower(filter_value) || '%%')"
        )
        filter_parameters.append(roles)
    if locations:
        conditions.append(
            "EXISTS (SELECT 1 FROM jsonb_array_elements_text(rc.locations) value "
            "CROSS JOIN unnest(%s::text[]) filter_value "
            "WHERE lower(value) LIKE '%%' || lower(filter_value) || '%%')"
        )
        filter_parameters.append(locations)

    vector = Vector(query_vector)
    parameters = [vector, *filter_parameters, vector, limit]
    sql = f"""
        SELECT rc.resume_id, rc.chunk_text,
               GREATEST(0, 1 - (rc.embedding <=> %s)) AS similarity
        FROM resume_chunks rc
        WHERE {' AND '.join(conditions)}
        ORDER BY rc.embedding <=> %s
        LIMIT %s
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, parameters)
        rows = cur.fetchall()
    return [
        {"resume_id": row[0], "text": row[1], "similarity": float(row[2])}
        for row in rows
    ]


def search_best_resume_chunks_per_resume(
    query_vector: list[float],
    *,
    chunks_per_resume: int = 3,
) -> list[dict]:
    vector = Vector(query_vector)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT resume_set.resume_id, nearest.chunk_text, nearest.similarity
            FROM (
                SELECT DISTINCT resume_id
                FROM resume_chunks
                WHERE embedding_model = %s
            ) AS resume_set
            CROSS JOIN LATERAL (
                SELECT rc.chunk_text,
                       GREATEST(0, 1 - (rc.embedding <=> %s)) AS similarity
                FROM resume_chunks rc
                WHERE rc.resume_id = resume_set.resume_id
                  AND rc.embedding_model = %s
                ORDER BY rc.embedding <=> %s
                LIMIT %s
            ) AS nearest
            ORDER BY nearest.similarity DESC;
            """,
            (
                EMBEDDING_MODEL,
                vector,
                EMBEDDING_MODEL,
                vector,
                chunks_per_resume,
            ),
        )
        rows = cur.fetchall()

    return [
        {"resume_id": row[0], "text": row[1], "similarity": float(row[2])}
        for row in rows
    ]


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
                   r.user_id, r.masked_text, r.roles, r.locations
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
                   r.user_id, r.masked_text, r.roles, r.locations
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
        "roles": row[14] or [],
        "locations": row[15] or [],
    }
