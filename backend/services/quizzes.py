from __future__ import annotations
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from backend.config.settings import get_settings
from backend.database.repositories import documents as document_repo
from backend.database.repositories import quizzes as quiz_repo
from backend.rag.vectorstore import sample_course_chunks
from backend.utils.citations import format_source_ref, normalize_source_ref
from backend.utils.json_extract import extract_json_array

SYSTEM_PROMPT = """Sen yalnızca verilen ders notu parçalarından çoktan seçmeli test üreten bir asistansın.
Kurallar:
1. Yalnızca verilen BAĞLAM içeriğini kullan.
2. Harici bilgi, tahmin veya genel kültür ekleme.
3. Her soru 4 seçenekli olmalı.
4. correct_index 0-3 arasında olmalı (doğru seçeneğin indeksi).
5. Her soruda kısa bir explanation olmalı (doğru cevabın gerekçesi, yalnızca bağlama dayalı).
6. Türkçe yaz.
7. Yanıt yalnızca şu JSON nesnesi olsun (markdown yok):
{"questions":[{"question":"...","options":["A","B","C","D"],"correct_index":0,"explanation":"...","source_ref":"Belge: dosya.pdf | Sayfa: 3"}]}
8. "questions" dizisinde istenen sayıda soru olmalı.
9. source_ref tek satır: Belge: dosya.pdf | Sayfa: 3
10. Her soru farklı bir konuyu/noktayı sorsun; tekrar etme."""


class QuizServiceError(Exception):
    """Test üretimi başarısız."""


def _question_schema(n: int) -> dict:
    n = max(1, int(n))
    return {
        "type": "object",
        "properties": {
            "questions": {
                "type": "array",
                "minItems": n,
                "maxItems": n,
                "items": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string"},
                        "options": {
                            "type": "array",
                            "minItems": 4,
                            "maxItems": 4,
                            "items": {"type": "string"},
                        },
                        "correct_index": {"type": "integer"},
                        "explanation": {"type": "string"},
                        "source_ref": {"type": "string"},
                    },
                    "required": ["question", "options", "correct_index", "explanation"],
                },
            }
        },
        "required": ["questions"],
    }


def _make_model(question_count: int) -> ChatOllama:
    settings = get_settings()
    return ChatOllama(
        model=settings.model_name,
        base_url=settings.base_url,
        temperature=0.35,
        format=_question_schema(question_count),
    )


def _build_context(samples: list[dict]) -> str:
    parts: list[str] = []
    for index, item in enumerate(samples, start=1):
        meta = item.get("metadata") or {}
        filename = str(meta.get("filename") or "bilinmeyen.pdf")
        page = int(meta.get("page") or 0)
        text = str(item.get("document") or "").strip()
        if not text:
            continue
        parts.append(
            f"[Parça {index}]\nBelge: {filename}\nSayfa: {page}\n{text}"
        )
    return "\n\n".join(parts)


def _slice_samples(samples: list[dict], offset: int, window: int) -> list[dict]:
    if not samples:
        return []
    n = len(samples)
    window = max(1, min(window, n))
    start = offset % n
    out: list[dict] = []
    for i in range(window):
        out.append(samples[(start + i) % n])
    return out


def _normalize_question(
    item: dict,
    *,
    fallback_filename: str | None = None,
    fallback_page: int | None = None,
) -> dict | None:
    question = str(item.get("question") or "").strip()
    options_raw = item.get("options")
    if not isinstance(options_raw, list):
        return None

    options = [str(opt).strip() for opt in options_raw if str(opt).strip()]
    if len(options) < 2:
        return None
    options = options[:4]

    try:
        correct_index = int(item.get("correct_index"))
    except (TypeError, ValueError):
        return None

    if correct_index < 0 or correct_index >= len(options):
        return None

    explanation = str(item.get("explanation") or "").strip()
    if not question or not explanation:
        return None

    source_ref = normalize_source_ref(
        str(item.get("source_ref") or ""),
        fallback_filename=fallback_filename,
        fallback_page=fallback_page,
    )
    if source_ref is None and fallback_filename is not None and fallback_page is not None:
        source_ref = format_source_ref(fallback_filename, fallback_page)

    return {
        "question": question,
        "options": options,
        "correct_index": correct_index,
        "explanation": explanation,
        "source_ref": source_ref,
    }


def _questions_from_raw(
    raw: str,
    *,
    fallback_filename: str | None,
    fallback_page: int | None,
    limit: int,
) -> list[dict]:
    parsed = extract_json_array(raw)
    out: list[dict] = []
    for item in parsed:
        normalized = _normalize_question(
            item,
            fallback_filename=fallback_filename,
            fallback_page=fallback_page,
        )
        if normalized:
            out.append(normalized)
        if len(out) >= limit:
            break
    return out


def _merge_unique(existing: list[dict], incoming: list[dict], limit: int) -> list[dict]:
    seen = {str(q.get("question") or "").strip().casefold() for q in existing}
    merged = list(existing)
    for item in incoming:
        key = str(item.get("question") or "").strip().casefold()
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(item)
        if len(merged) >= limit:
            break
    return merged


def _invoke_for_count(prompt: str, question_count: int) -> str:
    try:
        response = _make_model(question_count).invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ]
        )
    except Exception as exc:  
        try:
            settings = get_settings()
            response = ChatOllama(
                model=settings.model_name,
                base_url=settings.base_url,
                temperature=0.35,
                format="json",
            ).invoke(
                [
                    SystemMessage(content=SYSTEM_PROMPT),
                    HumanMessage(content=prompt),
                ]
            )
        except Exception as exc2:
            raise QuizServiceError(
                "test üretmedi. "
            ) from exc2

    content = getattr(response, "content", None)
    if isinstance(content, list):
        parts = []
        for chunk in content:
            if isinstance(chunk, str):
                parts.append(chunk)
            elif isinstance(chunk, dict) and "text" in chunk:
                parts.append(str(chunk["text"]))
            else:
                parts.append(str(chunk))
        return "\n".join(parts).strip()
    if isinstance(content, str):
        return content.strip()
    return str(content or "").strip()


def _resolve_document_ids(course_id: int, document_ids: list[int] | None) -> list[int]:
    raw_ids = [int(doc_id) for doc_id in (document_ids or []) if int(doc_id) > 0]
    selected = sorted(set(raw_ids))
    if not selected:
        raise QuizServiceError(
            "En az bir PDF seçmelisiniz. Test yalnızca seçilen belgelerden üretilir."
        )

    ready_ids: list[int] = []
    for doc_id in selected:
        doc = document_repo.get_document(course_id, doc_id)
        if doc is None:
            raise QuizServiceError(f"Seçilen belge bu derste bulunamadı")
        if doc.get("status") != "ready":
            raise QuizServiceError(
                f"“{doc.get('filename') or doc_id}” henüz indekslenmedi. "
                "Yalnızca indekslenmiş PDF'ler kullanılabilir."
            )
        ready_ids.append(doc_id)

    return ready_ids


def _difficulty_instruction(difficulty: str) -> str:
    level = (difficulty or "medium").strip().lower()
    if level == "easy":
        return (
            "Zorluk: KOLAY.\n"
            "- Temel bilgi ve doğrudan hatırlama soruları sor.\n"
            "- Çeldiriciler bariz yanlış olsun.\n"
            "- Açıklamalar kısa ve net olsun."
        )
    if level == "hard":
        return (
            "Zorluk: ZOR.\n"
            "- Analiz, karşılaştırma, çıkarım ve ince ayrıntı gerektirsin.\n"
            "- Çeldiriciler birbirine yakın ve zor ayırt edilir olsun.\n"
            "- Tek bir cümleyi ezberlemek yetmesin."
        )
    return (
        "Zorluk: ORTA.\n"
        "- Anlama ve uygulama düzeyinde sorular üret.\n"
        "- Çeldiriciler makul olsun; ne çok kolay ne aşırı zor.\n"
        "- Açıklamalar bağlama dayalı ve net olsun."
    )


def generate_quiz(
    course_id: int,
    count: int = 5,
    title: str | None = None,
    document_ids: list[int] | None = None,
    difficulty: str = "medium",
) -> dict:
    count = max(1, min(int(count), 20))
    selected_ids = _resolve_document_ids(course_id, document_ids)
    samples = sample_course_chunks(
        course_id,
        limit=max(count * 3, 12),
        document_ids=selected_ids,
    )
    if not samples:
        raise QuizServiceError(
            "Seçilen PDF'lerde kullanılabilir içerik yok. "
        )

    full_context = _build_context(samples)
    if not full_context:
        raise QuizServiceError("Test üretmek için yeterli metin bulunamadı.")

    quiz_title = (title or "").strip() or "Ders testi"
    difficulty_text = _difficulty_instruction(difficulty)
    fallback_meta = samples[0].get("metadata") or {}
    fallback_filename = str(fallback_meta.get("filename") or "") or None
    fallback_page = int(fallback_meta.get("page") or 0) if fallback_filename else None

    questions: list[dict] = []
    last_raw = ""

    prompt = (
        f"BAĞLAM:\n{full_context}\n\n"
        f"{difficulty_text}\n\n"
        f"Bu bağlamdan tam olarak {count} farklı çoktan seçmeli soru üret.\n"
        f'JSON içinde "questions" dizisi tam {count} eleman içermeli.\n'
        "Her soruda 4 seçenek, doğru indeks ve kısa açıklama olsun.\n"
        "Her soru farklı bir nokta sorsun."
    )
    last_raw = _invoke_for_count(prompt, count)
    questions = _merge_unique(
        [],
        _questions_from_raw(
            last_raw,
            fallback_filename=fallback_filename,
            fallback_page=fallback_page,
            limit=count,
        ),
        count,
    )

    attempt = 0
    max_attempts = count * 4
    while len(questions) < count and attempt < max_attempts:
        need = count - len(questions)
        window = min(4, len(samples))
        slice_ctx = _build_context(_slice_samples(samples, attempt * 2, window))
        avoid = "\n".join(f"- {q['question']}" for q in questions[-15:])
        ask = 1
        prompt = (
            f"BAĞLAM:\n{slice_ctx or full_context}\n\n"
            f"{difficulty_text}\n\n"
            f"Bu bağlamdan tam olarak {ask} YENİ çoktan seçmeli soru üret.\n"
            f'JSON "questions" dizisinde tam {ask} eleman olsun.\n'
            f"Hâlâ {need} soruya daha ihtiyaç var (hedef toplam {count}).\n"
            "Her soruda 4 seçenek, doğru indeks ve kısa açıklama olsun.\n"
            "Aşağıdakilerle aynı veya çok benzer soru yazma:\n"
            f"{avoid or '(yok)'}"
        )
        last_raw = _invoke_for_count(prompt, ask)
        before = len(questions)
        questions = _merge_unique(
            questions,
            _questions_from_raw(
                last_raw,
                fallback_filename=fallback_filename,
                fallback_page=fallback_page,
                limit=need,
            ),
            count,
        )
        attempt += 1
        if len(questions) == before:
            continue

    if not questions:
        preview = (last_raw or "")[:180].replace("\n", " ")
        raise QuizServiceError(
            "Model geçerli test sorusu üretemedi. "
        )

    if len(questions) < count:
        raise QuizServiceError(
            "Tekrar deneyin veya soru sayısını biraz düşürün."
        )

    return quiz_repo.create_quiz_with_questions(
        course_id=course_id,
        title=quiz_title,
        questions=questions[:count],
    )
