from __future__ import annotations
import json
from pathlib import Path
from backend.rag.pdf_loader import ExtractedPdf

def extracted_sidecar_path(pdf_path: str | Path) -> Path:
    path = Path(pdf_path)
    return path.with_suffix(path.suffix + ".extracted.json")

def save_extracted_pages(pdf_path: str | Path, extracted: ExtractedPdf) -> Path:
    target = extracted_sidecar_path(pdf_path)
    payload = {
        "page_count": extracted.page_count,
        "pages": [{"page": p.page, "text": p.text} for p in extracted.pages],
    }
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return target


def delete_extracted_sidecar(pdf_path: str | Path) -> None:
    path = extracted_sidecar_path(pdf_path)
    if path.is_file():
        path.unlink(missing_ok=True)


def load_extracted_pages(pdf_path: str | Path) -> ExtractedPdf | None:
    path = extracted_sidecar_path(pdf_path)
    if not path.is_file():
        return None

    from backend.rag.pdf_loader import PageText

    data = json.loads(path.read_text(encoding="utf-8"))
    pages = [
        PageText(page=int(item["page"]), text=str(item["text"]))
        for item in data.get("pages", [])
    ]
    return ExtractedPdf(
        pages=pages,
        page_count=int(data.get("page_count", len(pages))),
    )
