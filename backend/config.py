import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_MODEL = os.getenv("GROQ_MODEL")

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2",
)

EMBEDDING_CACHE_FOLDER = os.getenv(
    "EMBEDDING_CACHE_FOLDER",
    str(BASE_DIR / ".model_cache"),
)

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER")
