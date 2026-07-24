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

            skills JSONB,

            companies JSONB,

            number_of_companies INT,

            graduation_year INT,

            years_of_experience INT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        );""")

        

        cur.execute("""
        CREATE TABLE IF NOT EXISTS job_descriptions(

            id SERIAL PRIMARY KEY,

            file_name VARCHAR(255),

            file_path TEXT,

            jd_text TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        );
        """)
    print("Database Initialized")
