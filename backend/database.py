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
            # The first initialization connection creates the extension.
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

        cur.execute("""
        CREATE TABLE IF NOT EXISTS resume_requirement_embeddings(

            id BIGSERIAL PRIMARY KEY,

            resume_id INT NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,

            chunk_index INT NOT NULL,

            chunk_text TEXT NOT NULL,

            embedding VECTOR(384) NOT NULL,

            embedding_model TEXT NOT NULL,

            content_hash TEXT NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            UNIQUE (resume_id, chunk_index)

        );
        """)

        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_resume_requirement_embeddings_lookup
        ON resume_requirement_embeddings
            (resume_id, content_hash, embedding_model);
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS job_soft_requirement_embeddings(

            id BIGSERIAL PRIMARY KEY,

            job_description_id INT NOT NULL
                REFERENCES job_descriptions(id) ON DELETE CASCADE,

            requirement_index INT NOT NULL,

            canonical_name TEXT NOT NULL,

            source_text TEXT NOT NULL,

            embedding VECTOR(384) NOT NULL,

            embedding_model TEXT NOT NULL,

            content_hash TEXT NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            UNIQUE (job_description_id, requirement_index)

        );
        """)

        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_job_soft_embeddings_lookup
        ON job_soft_requirement_embeddings
            (job_description_id, content_hash, embedding_model);
        """)

        cur.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'resume_requirement_embeddings'
                  AND column_name = 'embedding'
                  AND udt_name = '_float8'
            ) THEN
                ALTER TABLE resume_requirement_embeddings
                ALTER COLUMN embedding TYPE VECTOR(384)
                USING embedding::VECTOR(384);
            END IF;

            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'job_soft_requirement_embeddings'
                  AND column_name = 'embedding'
                  AND udt_name = '_float8'
            ) THEN
                ALTER TABLE job_soft_requirement_embeddings
                ALTER COLUMN embedding TYPE VECTOR(384)
                USING embedding::VECTOR(384);
            END IF;
        END
        $$;
        """)

        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_resume_embeddings_hnsw
        ON resume_requirement_embeddings
        USING hnsw (embedding vector_cosine_ops);
        """)

        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_job_soft_embeddings_hnsw
        ON job_soft_requirement_embeddings
        USING hnsw (embedding vector_cosine_ops);
        """)
    print("Database Initialized")
