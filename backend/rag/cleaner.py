from __future__ import annotations
import re
from backend.rag.pdf_loader import ExtractedPdf, PageText

_MULTI_SPACE = re.compile(r"[ \t]+")
_MULTI_NEWLINE = re.compile(r"\n{3,}")
_HYPHEN_BREAK = re.compile(r"(\w)-\n(\w)")

def clean_text(text: str) -> str:
    if not text:
        return ""

    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _HYPHEN_BREAK.sub(r"\1\2", cleaned)
    cleaned = _MULTI_SPACE.sub(" ", cleaned)
    lines = [line.strip() for line in cleaned.split("\n")]
    cleaned = "\n".join(lines)
    cleaned = _MULTI_NEWLINE.sub("\n\n", cleaned)
    return cleaned.strip()


def clean_extracted_pdf(extracted: ExtractedPdf) -> ExtractedPdf:
    cleaned_pages: list[PageText] = []
    for page in extracted.pages:
        text = clean_text(page.text)
        if text:
            cleaned_pages.append(PageText(page=page.page, text=text))

    return ExtractedPdf(
        pages=cleaned_pages,
        page_count=extracted.page_count,
    )
