"""Reset all application data while preserving the database schema."""

from __future__ import annotations

import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import get_connection, initialize_database  # noqa: E402


def reset_database() -> None:
    initialize_database()
    with get_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            """
            TRUNCATE TABLE
                resume_job_descriptions,
                resumes,
                job_descriptions,
                users
            RESTART IDENTITY CASCADE;
            """
        )
    print("Database reset complete. All application rows were removed.")


if __name__ == "__main__":
    reset_database()
