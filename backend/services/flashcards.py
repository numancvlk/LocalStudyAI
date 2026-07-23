from __future__ import annotations
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from backend.config.settings import get_settings
from backend.database.repositories import documents as document_repo
from backend.database.repositories import flashcards as flashcard_repo
from backend.rag.vectorstore import sample_course_chunks
from backend.utils.citations import format_source_ref, normalize_source_ref
from backend.utils.json_extract import extract_json_array

SYSTEM_PROMPT = """Sen yalnızca verilen ders notu parçalarından flashcard üreten bir asistansın.
Kurallar:
1. Yalnızca verilen BAĞLAM içeriğini kullan.
2. Harici bilgi ekleme.
3. Her kartta front (soru/kavram) ve back (cevap) olsun.
4. Türkçe yaz.
5. Yanıt yalnızca şu JSON nesnesi olsun:
{"cards":[{"front":"...","back":"...","source_ref":"Belge: dosya.pdf | Sayfa: 1"}]}
6. "cards" dizisinde istenen sayıda kart olmalı.
7. source_ref tek satır: Belge: dosya.pdf | Sayfa: 1"""


class FlashcardServiceError(Exception):
    """Flashcard üretimi başarısız."""


def _card_schema(n: int) -> dict:
    n = max(1, int(n))
    return {
        "type": "object",
        "properties": {
            "cards": {
                "type": "array",
                "minItems": n,
                "maxItems": n,
                "items": {
                    "type": "object",
                    "properties": {
                        "front": {"type": "string"},
                        "back": {"type": "string"},
                        "source_ref": {"type": "string"},
                    },
                    "required": ["front", "back"],
                },
            }
        },
        "required": ["cards"],
    }


def _make_model(card_count: int) -> ChatOllama:
    settings = get_settings()
    return ChatOllama(
        model=settings.model_name,
        base_url=settings.base_url,
        temperature=0.4,
        format=_card_schema(card_count),
    )


def _build_context(samples: list[dict]) -> str:
    parts: list[str] = []
    for index, item in enumerate(samples, start=1):
        meta = item.get("metadata") or {}
        filename = str(meta.get("filename") or "")
        page = int(meta.get("page") or 0)
        text = str(item.get("document") or "").strip()
        if not text:
            continue
        parts.append(
            f"[Parça {index}]\nBelge: {filename}\nSayfa: {page}\n{text}"
        )
    return "\n\n".join(parts)


def _pick_text(item: dict, *keys: str) -> str:
    for key in keys:
        value = item.get(key)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return ""


def _normalize_card(
    item: dict,
    *,
    fallback_filename: str | None = None,
    fallback_page: int | None = None,
) -> dict | None:
    front = _pick_text(
        item,
        "front",
        "Front",
        "ön",
        "on",
        "question",
        "soru",
        "term",
        "kavram",
        "title",
    )
    back = _pick_text(
        item,
        "back",
        "Back",
        "arka",
        "answer",
        "cevap",
        "definition",
        "tanim",
        "açıklama",
        "aciklama",
        "explanation",
    )
    if not front or not back:
        return None

    source_ref = normalize_source_ref(
        str(item.get("source_ref") or item.get("source") or ""),
        fallback_filename=fallback_filename,
        fallback_page=fallback_page,
    )
    if source_ref is None and fallback_filename is not None and fallback_page is not None:
        source_ref = format_source_ref(fallback_filename, fallback_page)

    return {"front": front, "back": back, "source_ref": source_ref}


def _invoke_for_count(prompt: str, card_count: int) -> str:
    try:
        response = _make_model(card_count).invoke(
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
                temperature=0.4,
                format="json",
            ).invoke(
                [
                    SystemMessage(content=SYSTEM_PROMPT),
                    HumanMessage(content=prompt),
                ]
            )
        except Exception as exc2:  
            raise FlashcardServiceError(
                "flashcard üretmedi. "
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


def _cards_from_raw(
    raw: str,
    *,
    fallback_filename: str | None,
    fallback_page: int | None,
) -> list[dict]:
    cards: list[dict] = []
    for item in extract_json_array(raw):
        normalized = _normalize_card(
            item,
            fallback_filename=fallback_filename,
            fallback_page=fallback_page,
        )
        if normalized:
            cards.append(normalized)
    return cards


def _front_key(front: str) -> str:
    return " ".join(front.casefold().split())


def _merge_unique(existing: list[dict], newcomers: list[dict], limit: int) -> list[dict]:
    seen = {_front_key(c["front"]) for c in existing}
    merged = list(existing)
    for card in newcomers:
        key = _front_key(card["front"])
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(card)
        if len(merged) >= limit:
            break
    return merged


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


def _resolve_document_ids(course_id: int, document_ids: list[int] | None) -> list[int]:
    raw_ids = [int(doc_id) for doc_id in (document_ids or []) if int(doc_id) > 0]
    selected = sorted(set(raw_ids))
    if not selected:
        raise FlashcardServiceError(
            "En az bir PDF seçmelisiniz. Flashcard yalnızca seçilen belgelerden üretilir."
        )

    ready_ids: list[int] = []
    for doc_id in selected:
        doc = document_repo.get_document(course_id, doc_id)
        if doc is None:
            raise FlashcardServiceError(f"Seçilen belge bu derste bulunamadı")
        if doc.get("status") != "ready":
            raise FlashcardServiceError(
                "Yalnızca indekslenmiş PDF'ler kullanılabilir."
            )
        ready_ids.append(doc_id)

    return ready_ids


def _difficulty_instruction(difficulty: str) -> str:
    level = (difficulty or "medium").strip().lower()
    if level == "easy":
        return (
            "Zorluk: KOLAY.\n"
            "- Temel tanımlar ve doğrudan hatırlama sor.\n"
            "- Kısa, net, tek kavramlı kartlar üret.\n"
            "- Cevaplar basit ve açık olsun."
        )
    if level == "hard":
        return (
            "Zorluk: ZOR.\n"
            "- Analiz, karşılaştırma, çıkarım ve ince ayrıntılar sor.\n"
            "- Tek bir tanımı ezberlemek yetmesin; bağ kurmayı gerektirsin.\n"
            "- Cevaplar daha ayrıntılı ve dikkat isteyen olsun."
        )
    return (
        "Zorluk: ORTA.\n"
        "- Anlama ve uygulama düzeyinde sorular üret.\n"
        "- Ne çok basit hatırlama ne de aşırı karmaşık olsun.\n"
        "- Cevaplar net ama biraz açıklama içersin."
    )


def generate_flashcards(
    course_id: int,
    count: int = 6,
    title: str | None = None,
    document_ids: list[int] | None = None,
    difficulty: str = "medium",
) -> dict:
    count = max(1, min(int(count), 30))
    selected_ids = _resolve_document_ids(course_id, document_ids)
    samples = sample_course_chunks(
        course_id,
        limit=max(count * 3, 12),
        document_ids=selected_ids,
    )
    if not samples:
        raise FlashcardServiceError(
            "Seçilen PDF'lerde kullanılabilir içerik yok. "
        )

    full_context = _build_context(samples)
    if not full_context:
        raise FlashcardServiceError("Flashcard üretmek için yeterli metin bulunamadı.")

    set_title = (title or "").strip() or "Yeni Flashcard Seti"
    difficulty_text = _difficulty_instruction(difficulty)
    fallback_meta = samples[0].get("metadata") or {}
    fallback_filename = str(fallback_meta.get("filename") or "") or None
    fallback_page = int(fallback_meta.get("page") or 0) if fallback_filename else None

    cards: list[dict] = []
    last_raw = ""

    prompt = (
        f"BAĞLAM:\n{full_context}\n\n"
        f"{difficulty_text}\n\n"
        f"Bu bağlamdan tam olarak {count} farklı flashcard üret.\n"
        f'JSON içinde "cards" dizisi tam {count} eleman içermeli.\n'
        "Her kart farklı bir kavram/soru olsun."
    )
    last_raw = _invoke_for_count(prompt, count)
    cards = _merge_unique(
        [],
        _cards_from_raw(
            last_raw,
            fallback_filename=fallback_filename,
            fallback_page=fallback_page,
        ),
        count,
    )

    attempt = 0
    max_attempts = count * 4
    while len(cards) < count and attempt < max_attempts:
        need = count - len(cards)
        window = min(4, len(samples))
        slice_ctx = _build_context(_slice_samples(samples, attempt * 2, window))
        avoid = "\n".join(f"- {c['front']}" for c in cards[-15:])
        ask = 1  
        prompt = (
            f"BAĞLAM:\n{slice_ctx or full_context}\n\n"
            f"{difficulty_text}\n\n"
            f"Bu bağlamdan tam olarak {ask} YENİ flashcard üret.\n"
            f'JSON "cards" dizisinde tam {ask} eleman olsun.\n'
            f"Hâlâ {need} karta daha ihtiyaç var (hedef toplam {count}).\n"
            "Aşağıdakilerle aynı veya çok benzer ön yüz yazma:\n"
            f"{avoid or '(yok)'}"
        )
        last_raw = _invoke_for_count(prompt, ask)
        before = len(cards)
        cards = _merge_unique(
            cards,
            _cards_from_raw(
                last_raw,
                fallback_filename=fallback_filename,
                fallback_page=fallback_page,
            ),
            count,
        )
        attempt += 1
        if len(cards) == before:
            continue

    if not cards:
        preview = (last_raw or "")[:180].replace("\n", " ")
        raise FlashcardServiceError(
            "Model geçerli flashcard JSON'u üretemedi. "
        )

    if len(cards) < count:
        raise FlashcardServiceError(
            "Tekrar deneyin veya kart sayısını biraz düşürün."
        )

    return flashcard_repo.create_set_with_cards(
        course_id=course_id,
        title=set_title,
        cards=cards[:count],
    )
