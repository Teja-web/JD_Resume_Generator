import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from config import EMBEDDING_CACHE_FOLDER, EMBEDDING_MODEL
from services.resume_repository import (
    get_cached_job_requirement_embeddings,
    get_cached_resume_embeddings,
    replace_job_requirement_embeddings,
    replace_resume_embeddings,
)


class EmbeddingUnavailableError(RuntimeError):
    pass


_embedding_model: Any | None = None


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def chunk_resume_text(
    text: str,
    *,
    max_chars: int = 700,
    max_chunks: int = 60,
) -> list[str]:
    """Split masked resume text into compact evidence-preserving chunks."""
    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in text.splitlines()
        if line.strip()
    ]
    chunks: list[str] = []
    current: list[str] = []
    current_length = 0

    for line in lines:
        if current and current_length + len(line) + 1 > max_chars:
            chunks.append(" ".join(current))
            current = []
            current_length = 0
            if len(chunks) >= max_chunks:
                break

        current.append(line)
        current_length += len(line) + 1

    if current and len(chunks) < max_chunks:
        chunks.append(" ".join(current))

    return [chunk for chunk in chunks if len(chunk) >= 30]


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    model = _load_embedding_model()
    try:
        vectors = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
    except Exception as exc:
        raise EmbeddingUnavailableError(
            f"Could not generate embeddings with {EMBEDDING_MODEL}"
        ) from exc

    return [vector.tolist() for vector in vectors]


def get_or_create_resume_chunks(
    resume_id: int,
    masked_text: str,
) -> list[dict]:
    resume_hash = content_hash(masked_text)
    cached = get_cached_resume_embeddings(
        resume_id,
        resume_hash,
        EMBEDDING_MODEL,
    )
    if cached is not None:
        return cached

    texts = chunk_resume_text(masked_text)
    vectors = embed_texts(texts)
    chunks = [
        {"text": text, "embedding": vector}
        for text, vector in zip(texts, vectors)
    ]
    replace_resume_embeddings(
        resume_id,
        resume_hash,
        EMBEDDING_MODEL,
        chunks,
    )
    return chunks

def get_or_create_soft_requirement_vectors(
    job_description_id: int,
    requirements: list[dict],
) -> list[dict]:
    if not requirements:
        return []

    requirement_inputs = [
        {
            "canonical_name": requirement["canonical_name"],
            "source_text": requirement["source_text"],
            "text": (
                f"{requirement['name']}. "
                f"{requirement['source_text']}"
            ),
        }
        for requirement in requirements
    ]
    requirements_hash = content_hash(
        json.dumps(requirement_inputs, sort_keys=True, ensure_ascii=False)
    )
    cached = get_cached_job_requirement_embeddings(
        job_description_id,
        requirements_hash,
        EMBEDDING_MODEL,
    )
    if cached is not None:
        return cached

    vectors = embed_texts([item["text"] for item in requirement_inputs])
    embedded_requirements = [
        {
            "canonical_name": item["canonical_name"],
            "source_text": item["source_text"],
            "embedding": vector,
        }
        for item, vector in zip(requirement_inputs, vectors)
    ]
    replace_job_requirement_embeddings(
        job_description_id,
        requirements_hash,
        EMBEDDING_MODEL,
        embedded_requirements,
    )
    return embedded_requirements


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or len(left) != len(right):
        return 0.0

    dot_product = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        return 0.0
    return max(-1.0, min(1.0, dot_product / (left_norm * right_norm)))


def calibrated_similarity_score(similarity: float) -> float:
    """Map common sentence-transformer similarity into a stable 0..1 score."""
    lower_bound = 0.20
    upper_bound = 0.75
    score = (similarity - lower_bound) / (upper_bound - lower_bound)
    return round(max(0.0, min(1.0, score)), 4)


def _load_embedding_model():
    global _embedding_model
    if _embedding_model is not None:
        return _embedding_model

    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise EmbeddingUnavailableError(
            "sentence-transformers is not installed"
        ) from exc

    try:
        cache_folder = Path(EMBEDDING_CACHE_FOLDER)
        cache_folder.mkdir(parents=True, exist_ok=True)
        _embedding_model = SentenceTransformer(
            EMBEDDING_MODEL,
            cache_folder=str(cache_folder),
        )
    except Exception as exc:
        raise EmbeddingUnavailableError(
            f"Could not load embedding model {EMBEDDING_MODEL}"
        ) from exc
    return _embedding_model
