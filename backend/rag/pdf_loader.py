from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import fitz  

class PdfProcessingError(Exception):
    """PDF açılamaz."""


class ScannedPdfError(PdfProcessingError):
    """Taranmış metin yok."""


@dataclass(frozen=True)
class PageText:
    page: int
    text: str


@dataclass(frozen=True)
class ExtractedPdf:
    pages: list[PageText]
    page_count: int

    @property
    def full_text(self) -> str:
        return "\n\n".join(page.text for page in self.pages if page.text)


def _char_count(pages: list[PageText]) -> int:
    return sum(len(page.text.strip()) for page in pages)


def extract_pdf_text(source: str | Path | bytes) -> ExtractedPdf:
    try:
        if isinstance(source, (bytes, bytearray)):
            doc = fitz.open(stream=source, filetype="pdf")
        else:
            doc = fitz.open(str(source))
    except Exception as exc: 
        raise PdfProcessingError("PDF dosyası açılamadı.") from exc

    try:
        if doc.page_count < 1:
            raise PdfProcessingError("PDF boş görünüyor.")

        pages: list[PageText] = []
        for index in range(doc.page_count):
            page = doc.load_page(index)
            raw = page.get_text("text") or ""
            pages.append(PageText(page=index + 1, text=raw))

        if _char_count(pages) < 40:
            raise ScannedPdfError(
                "Bu PDF metin içermiyor. Taranmış veya görsel tabanlı belgeler desteklenmez."
            )

        return ExtractedPdf(pages=pages, page_count=doc.page_count)
    finally:
        doc.close()
