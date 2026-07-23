from __future__ import annotations
from backend.database.repositories import documents as document_repo
from backend.rag.chunker import chunk_extracted_pdf
from backend.rag.embeddings import EmbeddingError, embed_texts
from backend.rag.extracted_store import load_extracted_pages
from backend.rag.vectorstore import add_chunks, delete_document_chunks


class IndexingError(Exception):
    """Belge vektör indekslemesi başarısız."""

def index_document(course_id: int, document_id: int, *, force: bool = False) -> int:
    document = document_repo.get_document(course_id, document_id)
    if document is None:
        raise IndexingError("Belge bulunamadı.")

    if not force and document.get("status") == "ready":
        return 0

    document_repo.update_document(course_id, document_id, status="indexing")

    extracted = load_extracted_pages(document["stored_path"])
    if extracted is None or not extracted.pages:
        document_repo.update_document(course_id, document_id, status="failed")
        raise IndexingError("Çıkarılmış metin bulunamadı.")

    chunks = chunk_extracted_pdf(extracted)
    if not chunks:
        document_repo.update_document(course_id, document_id, status="failed")
        raise IndexingError("İndekslenecek metin parçası oluşmadı.")

    try:
        vectors = embed_texts([chunk.text for chunk in chunks])
    except EmbeddingError as exc:
        document_repo.update_document(course_id, document_id, status="failed")
        raise IndexingError(str(exc)) from exc

    delete_document_chunks(course_id, document_id)

    ids = [f"c{course_id}_d{document_id}_k{chunk.chunk_index}" for chunk in chunks]
    metadatas = [
        {
            "course_id": course_id,
            "document_id": document_id,
            "filename": document["filename"],
            "page": chunk.page,
            "chunk_index": chunk.chunk_index,
        }
        for chunk in chunks
    ]

    try:
        add_chunks(
            course_id,
            ids=ids,
            documents=[chunk.text for chunk in chunks],
            metadatas=metadatas,
            embeddings=vectors,
        )
    except Exception as exc: 
        document_repo.update_document(course_id, document_id, status="failed")
        raise IndexingError("Vektör veritabanına yazılamadı.") from exc

    document_repo.update_document(
        course_id,
        document_id,
        status="ready",
        page_count=extracted.page_count,
    )
    return len(chunks)


def index_document_task(course_id: int, document_id: int) -> None:
    try:
        index_document(course_id, document_id, force=True)
    except IndexingError as exc:
        pass
