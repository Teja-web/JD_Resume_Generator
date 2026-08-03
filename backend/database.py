from contextlib import contextmanager
from collections.abc import Iterator

import psycopg
from config import DATABASE_URL

@contextmanager
def get_connection() -> Iterator[psycopg.Connection]:
    """Open a database connection for one operation and close it afterwards."""
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")

    with psycopg.connect(DATABASE_URL) as connection:
        yield connection


def initialize_database():

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute("""
        CREATE TABLE IF NOT EXISTS users(

            U_id SERIAL PRIMARY KEY,

            name VARCHAR(255),

            email VARCHAR(255),

            phone VARCHAR(20)

        );
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS resumes(

            id SERIAL PRIMARY KEY,

            user_id INT REFERENCES users(U_id),

            file_name VARCHAR(255),

            file_path TEXT,

            resume_text TEXT,

            masked_text TEXT,

            skills JSONB,

            companies JSONB,

            number_of_companies INT,

            graduation_year INT,

            years_of_experience INT,

            "match" VARCHAR(3) DEFAULT 'NO',

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        );""")

        cur.execute("""
        ALTER TABLE resumes
        ADD COLUMN IF NOT EXISTS masked_text TEXT;
        """)

        cur.execute("""
        ALTER TABLE resumes
        ADD COLUMN IF NOT EXISTS "match" VARCHAR(3) DEFAULT 'NO';
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS job_descriptions(

            id SERIAL PRIMARY KEY,

            file_name VARCHAR(255),

            file_path TEXT,

            jd_text TEXT,

            requirements JSONB,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        );
        """)

        cur.execute("""
        ALTER TABLE job_descriptions
        ADD COLUMN IF NOT EXISTS requirements JSONB;
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS resume_job_descriptions(

            resume_id INT NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,

            user_id INT NOT NULL REFERENCES users(U_id) ON DELETE CASCADE,

            job_descrption_id INT NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,

            optimized_resume JSONB,

            PRIMARY KEY (resume_id, job_descrption_id)

        );
        """)

        cur.execute("""
        ALTER TABLE resume_job_descriptions
        ADD COLUMN IF NOT EXISTS optimized_resume JSONB;
        """)
    print("Database Initialized")
