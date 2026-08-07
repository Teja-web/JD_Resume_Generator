from contextlib import contextmanager
from collections.abc import Iterator

import psycopg
from pgvector.psycopg import register_vector
from config import DATABASE_URL

@contextmanager
def get_connection() -> Iterator[psycopg.Connection]:
    """Open a database connection for one operation and close it afterwards."""
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")

    with psycopg.connect(DATABASE_URL) as connection:
        try:
            register_vector(connection)
        except psycopg.ProgrammingError:
            pass
        yield connection


def initialize_database():

    with get_connection() as conn, conn.cursor() as cur:

        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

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

            roles JSONB DEFAULT '[]'::jsonb,

            locations JSONB DEFAULT '[]'::jsonb,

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
        ALTER TABLE resumes
        ADD COLUMN IF NOT EXISTS roles JSONB DEFAULT '[]'::jsonb;
        """)

        cur.execute("""
        ALTER TABLE resumes
        ADD COLUMN IF NOT EXISTS locations JSONB DEFAULT '[]'::jsonb;
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS job_descriptions(

            id SERIAL PRIMARY KEY,

            file_name VARCHAR(255),

            file_path TEXT,

            jd_text TEXT,

            requirements JSONB,

            jd_embedding VECTOR(384),

            embedding_model TEXT,

            embedding_content_hash TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        );
        """)

        cur.execute("""
        ALTER TABLE job_descriptions
        ADD COLUMN IF NOT EXISTS requirements JSONB;
        """)

        cur.execute("""
        ALTER TABLE job_descriptions
        ADD COLUMN IF NOT EXISTS jd_embedding VECTOR(384);
        """)

        cur.execute("""
        ALTER TABLE job_descriptions
        ADD COLUMN IF NOT EXISTS embedding_model TEXT;
        """)

        cur.execute("""
        ALTER TABLE job_descriptions
        ADD COLUMN IF NOT EXISTS embedding_content_hash TEXT;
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

        cur.execute("""
        CREATE TABLE IF NOT EXISTS resume_chunks(
            id BIGSERIAL PRIMARY KEY,
            resume_id INT NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
            chunk_index INT NOT NULL,
            chunk_text TEXT NOT NULL,
            embedding VECTOR(384) NOT NULL,
            embedding_model TEXT NOT NULL,
            content_hash TEXT NOT NULL,
            graduation_year INT,
            years_of_experience INT,
            roles JSONB NOT NULL DEFAULT '[]'::jsonb,
            locations JSONB NOT NULL DEFAULT '[]'::jsonb,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (resume_id, chunk_index)
        );
        """)

        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_resume_chunks_lookup
        ON resume_chunks (resume_id, content_hash, embedding_model);
        """)

        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_resume_chunks_hnsw
        ON resume_chunks USING hnsw (embedding vector_cosine_ops);
        """)

    print("Database Initialized")
