from __future__ import annotations
from functools import lru_cache
from typing import Any
import chromadb
from backend.config.settings import get_settings

def collection_name_for_course(course_id: int) -> str:
    return f"course_{course_id}"


@lru_cache
def get_chroma_client():
    settings = get_settings()
    settings.db_path2.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(settings.db_path2))


def get_or_create_course_collection(course_id: int):
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=collection_name_for_course(course_id),
        metadata={"course_id": str(course_id), "hnsw:space": "cosine"},
    )


def add_chunks(
    course_id: int,
    *,
    ids: list[str],
    documents: list[str],
    metadatas: list[dict[str, Any]],
    embeddings: list[list[float]],
) -> None:
    if not ids:
        return

    if not (len(ids) == len(documents) == len(metadatas) == len(embeddings)):
        raise ValueError("ids, documents, metadatas ve embeddings uzunlukları eşit olmalı.")

    normalized_meta: list[dict[str, Any]] = []
    for meta in metadatas:
        normalized_meta.append(
            {
                "course_id": int(meta["course_id"]),
                "document_id": int(meta["document_id"]),
                "filename": str(meta["filename"]),
                "page": int(meta["page"]),
                "chunk_index": int(meta.get("chunk_index", 0)),
            }
        )

    collection = get_or_create_course_collection(course_id)
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=normalized_meta,
        embeddings=embeddings,
    )


def delete_document_chunks(course_id: int, document_id: int) -> None:
    client = get_chroma_client()
    name = collection_name_for_course(course_id)

    try:
        collection = client.get_collection(name=name)
    except Exception:  
        return

    collection.delete(where={"document_id": int(document_id)})


def delete_course_collection(course_id: int) -> None:
    client = get_chroma_client()
    name = collection_name_for_course(course_id)
    try:
        client.delete_collection(name=name)
    except Exception:  
        return


def count_course_chunks(course_id: int) -> int:
    client = get_chroma_client()
    name = collection_name_for_course(course_id)
    try:
        collection = client.get_collection(name=name)
    except Exception:  
        return 0
    return int(collection.count())


def sample_course_chunks(
    course_id: int,
    limit: int = 6,
    document_ids: list[int] | None = None,
) -> list[dict[str, Any]]:
    if limit < 1:
        return []

    selected_ids = sorted({int(doc_id) for doc_id in (document_ids or []) if int(doc_id) > 0})
    if document_ids is not None and not selected_ids:
        return []

    client = get_chroma_client()
    name = collection_name_for_course(course_id)
    try:
        collection = client.get_collection(name=name)
    except Exception: 
        return []

    total = int(collection.count())
    if total < 1:
        return []

    fetch_limit = min(total, max(limit * 8, limit, 40) if selected_ids else min(limit, total))
    get_kwargs: dict[str, Any] = {
        "limit": fetch_limit,
        "include": ["documents", "metadatas"],
    }
    if len(selected_ids) == 1:
        get_kwargs["where"] = {"document_id": selected_ids[0]}
    elif len(selected_ids) > 1:
        get_kwargs["where"] = {"document_id": {"$in": selected_ids}}

    try:
        raw = collection.get(**get_kwargs)
    except Exception:  
        raw = collection.get(
            limit=min(total, max(fetch_limit, total)),
            include=["documents", "metadatas"],
        )

    documents = raw.get("documents") or []
    metadatas = raw.get("metadatas") or []

    allowed = set(selected_ids) if selected_ids else None
    results: list[dict[str, Any]] = []
    for index, document in enumerate(documents):
        meta = metadatas[index] if index < len(metadatas) else {}
        meta = meta or {}
        if allowed is not None:
            try:
                meta_doc_id = int(meta.get("document_id"))
            except (TypeError, ValueError):
                continue
            if meta_doc_id not in allowed:
                continue
        results.append(
            {
                "document": document,
                "metadata": meta,
            }
        )
        if len(results) >= limit:
            break
    return results


def query_course_chunks(
    course_id: int,
    *,
    query_embedding: list[float],
    top_k: int,
    document_ids: list[int] | None = None,
) -> list[dict[str, Any]]:
    if top_k < 1 or not query_embedding:
        return []

    selected_ids = sorted({int(doc_id) for doc_id in (document_ids or []) if int(doc_id) > 0})
    if document_ids is not None and not selected_ids:
        return []

    client = get_chroma_client()
    name = collection_name_for_course(course_id)
    try:
        collection = client.get_collection(name=name)
    except Exception: 
        return []

    total = int(collection.count())
    if total < 1:
        return []

    n_results = min(top_k, total)
    query_kwargs: dict[str, Any] = {
        "query_embeddings": [query_embedding],
        "n_results": n_results,
        "include": ["documents", "metadatas", "distances"],
    }
    if len(selected_ids) == 1:
        query_kwargs["where"] = {"document_id": selected_ids[0]}
    elif len(selected_ids) > 1:
        query_kwargs["where"] = {"document_id": {"$in": selected_ids}}

    try:
        raw = collection.query(**query_kwargs)
    except Exception: 
        if not selected_ids:
            return []
        raw = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(max(top_k * 8, top_k), total),
            include=["documents", "metadatas", "distances"],
        )

    documents = (raw.get("documents") or [[]])[0]
    metadatas = (raw.get("metadatas") or [[]])[0]
    distances = (raw.get("distances") or [[]])[0]

    allowed = set(selected_ids) if selected_ids else None
    results: list[dict[str, Any]] = []
    for index, document in enumerate(documents):
        meta = metadatas[index] if index < len(metadatas) else {}
        meta = meta or {}
        if allowed is not None:
            try:
                meta_doc_id = int(meta.get("document_id") or 0)
            except (TypeError, ValueError):
                continue
            if meta_doc_id not in allowed:
                continue
        distance = distances[index] if index < len(distances) else None
        results.append(
            {
                "document": document,
                "metadata": meta,
                "distance": float(distance) if distance is not None else None,
            }
        )
        if len(results) >= top_k:
            break
    return results
