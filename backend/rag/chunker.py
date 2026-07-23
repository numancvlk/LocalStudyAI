from __future__ import annotations
from dataclasses import dataclass
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.config.settings import get_settings
from backend.rag.pdf_loader import ExtractedPdf

@dataclass(frozen=True)
class TextChunk:
    text: str
    page: int
    chunk_index: int

def _splitter() -> RecursiveCharacterTextSplitter:
    settings = get_settings()
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

def chunk_extracted_pdf(extracted: ExtractedPdf) -> list[TextChunk]:
    splitter = _splitter()
    chunks: list[TextChunk] = []
    global_index = 0

    for page in extracted.pages:
        if not page.text.strip():
            continue
        parts = splitter.split_text(page.text)
        for part in parts:
            text = part.strip()
            if not text:
                continue
            chunks.append(
                TextChunk(
                    text=text,
                    page=page.page,
                    chunk_index=global_index,
                )
            )
            global_index += 1

    return chunks
