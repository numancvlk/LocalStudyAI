from __future__ import annotations
from functools import lru_cache
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from backend.config.settings import get_settings
from backend.database.repositories import chat as chat_repo
from backend.rag.retriever import (
    RetrievalError,
    RetrievedChunk,
    format_context,
    retrieve_relevant_chunks,
)
from backend.utils.citations import sources_from_chunk_metas

NOT_FOUND_REPLY = "Bu bilgi yüklediğiniz notlarda bulunmamaktadır."

SYSTEM_PROMPT = """Sen yalnızca kullanıcının yüklediği ders notlarına dayanan bir çalışma asistanısın.
Kurallar:
1. Yalnızca verilen BAĞLAM bölümündeki bilgilere dayanarak cevap ver.
2. Bağlamda olmayan bilgiyi uydurma, tahmin etme veya genel bilginle tamamlamaya çalışma.
3. Soru bağlamda yanıtlanamıyorsa birebir şu cümleyi yaz:
Bu bilgi yüklediğiniz notlarda bulunmamaktadır.
4. Cevabı Türkçe ve net tut.
5. Kaynak satırlarını cevaba yazma; kaynaklar sistem tarafından ayrı gösterilir."""


class ChatServiceError(Exception):
    """Sohbet başarısız."""


@lru_cache
def get_chat_model() -> ChatOllama:
    settings = get_settings()
    return ChatOllama(
        model=settings.model_name,
        base_url=settings.base_url,
        temperature=0,
    )


def _sources_from_chunks(chunks: list[RetrievedChunk]) -> list[dict]:
    metas = [
        {
            "filename": chunk.filename,
            "page": chunk.page,
            "document_id": chunk.document_id,
        }
        for chunk in chunks
    ]
    return sources_from_chunk_metas(metas)


def _generate_answer(question: str, context: str) -> str:
    prompt = (
        f"BAĞLAM:\n{context}\n\n"
        f"SORU:\n{question}\n\n"
        "Yalnızca bağlamdaki bilgilere göre cevap ver."
    )
    try:
        response = get_chat_model().invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ]
        )
    except Exception as exc: 
        raise ChatServiceError(
            "sohbet modeli yanıt vermedi. "
        ) from exc

    content = getattr(response, "content", None)
    if isinstance(content, str):
        text = content.strip()
    else:
        text = str(content or "").strip()

    if not text:
        return NOT_FOUND_REPLY
    return text


def answer_question(
    course_id: int,
    message: str,
    document_ids: list[int] | None = None,
) -> dict:
    question = (message or "").strip()
    if not question:
        raise ChatServiceError("Mesaj boş olamaz.")

    selected_ids = [int(doc_id) for doc_id in (document_ids or []) if int(doc_id) > 0]

    user_message = chat_repo.add_message(course_id, "user", question, sources=[])

    try:
        chunks = retrieve_relevant_chunks(
            course_id,
            question,
            document_ids=selected_ids if selected_ids else None,
        )
    except RetrievalError as exc:
        raise ChatServiceError(str(exc)) from exc

    if not chunks:
        answer = NOT_FOUND_REPLY
        sources: list[dict] = []
    else:
        context = format_context(chunks)
        answer = _generate_answer(question, context)
        sources = _sources_from_chunks(chunks)
        if answer.strip() == NOT_FOUND_REPLY:
            sources = []

    assistant_message = chat_repo.add_message(
        course_id,
        "assistant",
        answer,
        sources=sources,
    )

    return {
        "user_message": user_message,
        "assistant_message": assistant_message,
    }
