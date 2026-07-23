from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from backend.config.settings import get_settings
from backend.rag.embeddings import EmbeddingError, embed_query
from backend.rag.vectorstore import query_course_chunks

@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    filename: str
    page: int
    document_id: int
    score: float | None
    metadata: dict[str, Any]

class RetrievalError(Exception):
    """Sorgu retrieval başarısız."""

def retrieve_relevant_chunks(
    course_id: int,
    query: str,
    document_ids: list[int] | None = None,
) -> list[RetrievedChunk]:
    text = (query or "").strip()
    if not text:
        return []

    settings = get_settings()
    try:
        query_embedding = embed_query(text)
    except EmbeddingError as exc:
        raise RetrievalError(str(exc)) from exc

    try:
        raw = query_course_chunks(
            course_id,
            query_embedding=query_embedding,
            top_k=settings.top_k,
            document_ids=document_ids,
        )
    except Exception as exc:  
        raise RetrievalError("Vektör araması başarısız.") from exc

    results: list[RetrievedChunk] = []
    for item in raw:
        meta = item.get("metadata") or {}
        results.append(
            RetrievedChunk(
                text=str(item.get("document") or ""),
                filename=str(meta.get("filename") or ""),
                page=int(meta.get("page") or 0),
                document_id=int(meta.get("document_id") or 0),
                score=item.get("distance"),
                metadata=meta,
            )
        )
    return results


def format_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return ""

    parts: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        parts.append(
            f"[Kaynak {index}]\n"
            f"Belge: {chunk.filename}\n"
            f"Sayfa: {chunk.page}\n"
            f"{chunk.text}"
        )
    return "\n\n".join(parts)
