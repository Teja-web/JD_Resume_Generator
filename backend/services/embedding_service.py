import hashlib
from pathlib import Path
from typing import Any

from config import EMBEDDING_CACHE_FOLDER, EMBEDDING_MODEL


CHUNK_SIZE = 300
CHUNK_OVERLAP = 100
_model: Any | None = None


class EmbeddingUnavailableError(RuntimeError):
    pass


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    """Create fixed-size character chunks while preferring word boundaries."""
    normalized = " ".join(text.split())
    if not normalized:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        if end < len(normalized):
            boundary = normalized.rfind(" ", start, end)
            if boundary > start + chunk_size // 2:
                end = boundary
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(normalized):
            break
        start = max(start + 1, end - overlap)
    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    try:
        vectors = _load_model().encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
    except Exception as exc:
        raise EmbeddingUnavailableError("Could not generate embeddings") from exc
    return [vector.tolist() for vector in vectors]


def embed_text(text: str) -> list[float]:
    vectors = embed_texts([text])
    return vectors[0]


def index_resume(resume_id: int, text: str, metadata: dict) -> None:
    from services.resume_repository import (
        replace_resume_chunks,
        resume_chunks_are_current,
    )

    hash_value = content_hash(text)
    if resume_chunks_are_current(resume_id, hash_value):
        return
    chunks = chunk_text(text)
    replace_resume_chunks(
        resume_id,
        chunks,
        embed_texts(chunks),
        hash_value,
        metadata,
    )


def _load_model():
    global _model
    if _model is not None:
        return _model
    try:
        from sentence_transformers import SentenceTransformer

        cache = Path(EMBEDDING_CACHE_FOLDER)
        cache.mkdir(parents=True, exist_ok=True)
        try:
            _model = SentenceTransformer(
                EMBEDDING_MODEL,
                cache_folder=str(cache),
                local_files_only=True,
            )
        except Exception:
            _model = SentenceTransformer(
                EMBEDDING_MODEL,
                cache_folder=str(cache),
            )
    except Exception as exc:
        raise EmbeddingUnavailableError(
            f"Could not load embedding model {EMBEDDING_MODEL}"
        ) from exc
    return _model
