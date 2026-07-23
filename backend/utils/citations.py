from __future__ import annotations
import re
from typing import Any

def format_source_ref(filename: str, page: int) -> str:
    name = (filename or "").strip() or ""
    page_no = int(page or 0)
    return f"Belge: {name}\nSayfa: {page_no}"


def source_dict(filename: str, page: int, document_id: int | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {
        "filename": (filename or "").strip() or "",
        "page": int(page or 0),
    }
    if document_id is not None:
        item["document_id"] = int(document_id)
    return item


def sources_from_chunk_metas(metas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, int]] = set()
    sources: list[dict[str, Any]] = []
    for meta in metas:
        filename = str(meta.get("filename") or "")
        page = int(meta.get("page") or 0)
        key = (filename, page)
        if key in seen:
            continue
        seen.add(key)
        sources.append(
            source_dict(
                filename=filename,
                page=page,
                document_id=meta.get("document_id"),
            )
        )
    return sources


def normalize_source_ref(raw: str | None, fallback_filename: str | None = None, fallback_page: int | None = None) -> str | None:
    text = (raw or "").strip()
    if text:
        filename_match = re.search(
            r"Belge\s*:\s*(.+?)(?:\s*(?:\||\n)\s*Sayfa\s*:|$)",
            text,
            re.IGNORECASE | re.DOTALL,
        )
        page_match = re.search(r"Sayfa\s*:\s*(\d+)", text, re.IGNORECASE)
        filename = None
        page = None
        if filename_match:
            filename = filename_match.group(1).strip().strip("|").strip()
        if page_match:
            page = int(page_match.group(1))
        if filename and page is not None:
            return format_source_ref(filename, page)

    if fallback_filename is not None and fallback_page is not None:
        return format_source_ref(fallback_filename, fallback_page)
    return None


def format_sources_for_display(sources: list[dict[str, Any]]) -> list[str]:
    return [
        format_source_ref(
            str(src.get("filename") or "bilinmeyen.pdf"),
            int(src.get("page") or 0),
        )
        for src in sources
    ]
