from __future__ import annotations
from functools import lru_cache
from langchain_ollama import OllamaEmbeddings
from backend.config.settings import get_settings

class EmbeddingError(Exception):
    """embedding başarısız."""

@lru_cache
def get_embeddings() -> OllamaEmbeddings:
    settings = get_settings()
    return OllamaEmbeddings(
        model=settings.embedding_model_name,
        base_url=settings.base_url,
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    settings = get_settings()
    batch_size = max(1, settings.embedding_batch_size)
    embeddings = get_embeddings()
    vectors: list[list[float]] = []

    try:
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            batch_vectors = embeddings.embed_documents(batch)
            for vector in batch_vectors:
                vectors.append(list(map(float, vector)))
    except Exception as exc:
        raise EmbeddingError(
            "embedding başarısız "
        ) from exc

    return vectors


def embed_query(text: str) -> list[float]:
    try:
        vector = get_embeddings().embed_query(text)
    except Exception as exc:  
        raise EmbeddingError(
            "embedding başarısız"
        ) from exc
    return list(map(float, vector))
