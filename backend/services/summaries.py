from __future__ import annotations
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from backend.config.settings import get_settings
from backend.database.repositories import documents as document_repo
from backend.database.repositories import summaries as summary_repo
from backend.rag.vectorstore import sample_course_chunks
from backend.utils.citations import format_source_ref, normalize_source_ref
from backend.utils.json_extract import extract_json_array

SYSTEM_PROMPT = """Sen yalnızca verilen ders notu parçalarından özet üreten bir asistansın.
Kurallar:
1. Yalnızca verilen BAĞLAM içeriğini kullan.
2. Harici bilgi, tahmin veya genel kültür ekleme.
3. Türkçe yaz.
4. Özeti bölümler halinde yaz; her bölüm tek bir belgeye dayanmalı.
5. Yanıt yalnızca şu JSON nesnesi olsun (markdown yok):
{"sections":[{"heading":"...","text":"...","source_ref":"Belge: dosya.pdf | Sayfa: 3"}]}
6. source_ref tek satır: Belge: dosya.pdf | Sayfa: 3
7. heading kısa olsun; text açık ve anlaşılır olsun.
8. Farklı belgelerden gelen bilgileri ayrı bölümlerde tut; hangi belgeden geldiğini source_ref ile belirt."""


class SummaryServiceError(Exception):
    """Özet üretimi başarısız."""


_LENGTH_CONFIG = {
    "short": {
        "label": "KISA",
        "chunk_limit": 10,
        "section_min": 2,
        "section_max": 4,
        "instruction": (
            "Uzunluk: KISA.\n"
            "- 2–4 kısa bölüm yaz.\n"
            "- Her bölüm 2–4 cümle olsun; yalnızca ana noktaları ver."
        ),
    },
    "medium": {
        "label": "ORTA",
        "chunk_limit": 18,
        "section_min": 4,
        "section_max": 8,
        "instruction": (
            "Uzunluk: ORTA.\n"
            "- 4–8 bölüm yaz.\n"
            "- Her bölüm yeterli açıklama içersin; gereksiz ayrıntıya girme."
        ),
    },
    "long": {
        "label": "UZUN",
        "chunk_limit": 28,
        "section_min": 8,
        "section_max": 14,
        "instruction": (
            "Uzunluk: UZUN.\n"
            "- 8–14 bölüm yaz.\n"
            "- Konuları daha ayrıntılı ve kapsamlı özetle; yine yalnızca bağlama dayan."
        ),
    },
}


def _section_schema(min_items: int, max_items: int) -> dict:
    return {
        "type": "object",
        "properties": {
            "sections": {
                "type": "array",
                "minItems": min_items,
                "maxItems": max_items,
                "items": {
                    "type": "object",
                    "properties": {
                        "heading": {"type": "string"},
                        "text": {"type": "string"},
                        "source_ref": {"type": "string"},
                    },
                    "required": ["heading", "text", "source_ref"],
                },
            }
        },
        "required": ["sections"],
    }


def _make_model(min_items: int, max_items: int) -> ChatOllama:
    settings = get_settings()
    return ChatOllama(
        model=settings.model_name,
        base_url=settings.base_url,
        temperature=0.25,
        format=_section_schema(min_items, max_items),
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


def _normalize_section(
    item: dict,
    *,
    fallback_filename: str | None = None,
    fallback_page: int | None = None,
) -> dict | None:
    heading = str(item.get("heading") or "").strip()
    text = str(item.get("text") or "").strip()
    if not text:
        return None

    source_ref = normalize_source_ref(
        str(item.get("source_ref") or ""),
        fallback_filename=fallback_filename,
        fallback_page=fallback_page,
    )
    if source_ref is None and fallback_filename is not None and fallback_page is not None:
        source_ref = format_source_ref(fallback_filename, fallback_page)

    filename = None
    if source_ref:
        for line in source_ref.replace("|", "\n").splitlines():
            line = line.strip()
            if line.lower().startswith("belge:"):
                filename = line.split(":", 1)[1].strip() or None
                break
    if not filename:
        filename = fallback_filename

    return {
        "heading": heading or "Özet",
        "text": text,
        "source_ref": source_ref,
        "filename": filename,
    }


def _sections_from_raw(
    raw: str,
    *,
    fallback_filename: str | None,
    fallback_page: int | None,
    limit: int,
) -> list[dict]:
    parsed = extract_json_array(raw)
    out: list[dict] = []
    for item in parsed:
        normalized = _normalize_section(
            item,
            fallback_filename=fallback_filename,
            fallback_page=fallback_page,
        )
        if normalized:
            out.append(normalized)
        if len(out) >= limit:
            break
    return out


def _invoke(prompt: str, min_items: int, max_items: int) -> str:
    try:
        response = _make_model(min_items, max_items).invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ]
        )
    except Exception:  
        try:
            settings = get_settings()
            response = ChatOllama(
                model=settings.model_name,
                base_url=settings.base_url,
                temperature=0.25,
                format="json",
            ).invoke(
                [
                    SystemMessage(content=SYSTEM_PROMPT),
                    HumanMessage(content=prompt),
                ]
            )
        except Exception as exc2: 
            raise SummaryServiceError(
                "özet üretmedi. "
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
        raise SummaryServiceError(
            "En az bir PDF seçmelisiniz. Özet yalnızca seçilen belgelerden üretilir."
        )

    ready_ids: list[int] = []
    for doc_id in selected:
        doc = document_repo.get_document(course_id, doc_id)
        if doc is None:
            raise SummaryServiceError(f"Seçilen belge bu derste bulunamadı (id={doc_id}).")
        if doc.get("status") != "ready":
            raise SummaryServiceError(
                f"“{doc.get('filename') or doc_id}” henüz indekslenmedi. "
                "Yalnızca indekslenmiş PDF'ler kullanılabilir."
            )
        ready_ids.append(doc_id)
    return ready_ids


def generate_summary(
    course_id: int,
    title: str | None = None,
    document_ids: list[int] | None = None,
    length: str = "medium",
) -> dict:
    length_key = (length or "medium").strip().lower()
    if length_key not in _LENGTH_CONFIG:
        length_key = "medium"
    cfg = _LENGTH_CONFIG[length_key]

    selected_ids = _resolve_document_ids(course_id, document_ids)
    document_names: list[str] = []
    for doc_id in selected_ids:
        doc = document_repo.get_document(course_id, doc_id)
        if doc and doc.get("filename"):
            document_names.append(str(doc["filename"]))

    samples = sample_course_chunks(
        course_id,
        limit=cfg["chunk_limit"],
        document_ids=selected_ids,
    )
    if not samples:
        raise SummaryServiceError(
            "Seçilen PDF'lerde kullanılabilir içerik yok. "
            "Belgelerin indekslendiğinden emin olun."
        )

    full_context = _build_context(samples)
    if not full_context:
        raise SummaryServiceError("Özet üretmek için yeterli metin bulunamadı.")

    summary_title = (title or "").strip() or "Ders özeti"
    fallback_meta = samples[0].get("metadata") or {}
    fallback_filename = str(fallback_meta.get("filename") or "") or None
    fallback_page = int(fallback_meta.get("page") or 0) if fallback_filename else None

    prompt = (
        f"BAĞLAM:\n{full_context}\n\n"
        f"{cfg['instruction']}\n\n"
        f"Bu bağlamdan {cfg['section_min']}–{cfg['section_max']} bölümlük bir özet üret.\n"
        f'JSON içinde "sections" dizisi olsun.\n'
        "Her bölüm hangi belgeden geldiğini source_ref ile göstersin.\n"
        "Birden fazla belge varsa bölümleri belgelere göre ayır."
    )

    raw = _invoke(prompt, cfg["section_min"], cfg["section_max"])
    sections = _sections_from_raw(
        raw,
        fallback_filename=fallback_filename,
        fallback_page=fallback_page,
        limit=cfg["section_max"],
    )

    if not sections:
        preview = (raw or "")[:180].replace("\n", " ")
        raise SummaryServiceError(
            "Model geçerli özet üretemedi. "
        )

    return summary_repo.create_summary(
        course_id=course_id,
        title=summary_title,
        length=length_key,
        sections=sections,
        document_names=document_names,
    )
