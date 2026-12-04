"""Text chunking with overlap and strict metadata preservation."""

from __future__ import annotations

from typing import Any


def chunk_pages(
    pages: list[dict[str, Any]],
    scheme_id: str,
    pdf_filename: str,
    source_url: str = "",
    chunk_word_size: int = 320,
    overlap_words: int = 60,
) -> list[dict[str, Any]]:
    """Split extracted PDF pages into overlapping chunks retaining page & scheme metadata."""
    chunks: list[dict[str, Any]] = []
    step = max(1, chunk_word_size - overlap_words)

    for page in pages:
        text = (page.get("text") or "").strip()
        if not text:
            continue
        words = text.split()
        page_num = int(page["page_number"])
        heading = page.get("section_heading") or "General Section"

        if len(words) <= chunk_word_size:
            chunks.append(
                {
                    "scheme_id": scheme_id,
                    "pdf_filename": pdf_filename,
                    "page_number": page_num,
                    "section_heading": heading,
                    "source_url": source_url,
                    "chunk_text": text,
                }
            )
            continue

        for start in range(0, len(words), step):
            window = words[start : start + chunk_word_size]
            if not window:
                break
            chunks.append(
                {
                    "scheme_id": scheme_id,
                    "pdf_filename": pdf_filename,
                    "page_number": page_num,
                    "section_heading": heading,
                    "source_url": source_url,
                    "chunk_text": " ".join(window),
                }
            )
            if start + chunk_word_size >= len(words):
                break

    return chunks
