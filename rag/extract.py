"""PDF text extraction using PyMuPDF (fitz) with page-number preservation and error handling."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pymupdf


def clean_extracted_text(raw_text: str) -> str:
    """Clean extra whitespace, hyphenated line breaks, and control artifacts."""
    if not raw_text:
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    # Rejoin simple line-break hyphenations while keeping readability
    text = re.sub(r"-\n([a-z])", r"\1", text)
    # Collapse excessive blank lines and spaces
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def detect_section_heading(page_text: str) -> str:
    """Heuristically detect the top numbered or uppercase section heading on a page."""
    for line in page_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.isdigit() or len(stripped) < 4:
            continue
        if re.match(r"^(\d+(\.\d+)*\.?\s+[A-Z]|PART[\s-]+[AB]|Annexure)", stripped):
            return stripped[:120]
    return "General Section"


def extract_pdf_pages(pdf_path: Path | str) -> tuple[list[dict[str, Any]], str | None]:
    """Extract cleaned text page by page from a PDF file.

    Returns:
        (pages, error_message)
        where pages is a list of dicts: {page_number, section_heading, text}.
    """
    path = Path(pdf_path)
    if not path.exists():
        return [], f"PDF file not found: {path}"
    if not path.is_file():
        return [], f"Path is not a file: {path}"

    pages: list[dict[str, Any]] = []
    try:
        with pymupdf.open(str(path)) as doc:
            if doc.page_count == 0:
                return [], f"PDF contains 0 pages: {path.name}"
            for idx, page in enumerate(doc):
                raw_text = page.get_text("text") or ""
                cleaned = clean_extracted_text(raw_text)
                if not cleaned:
                    # Scanned/image-only page; keep placeholder note rather than failing silently
                    cleaned = "[No selectable text extracted on this page — scanned image or blank page; manual/OCR verification required.]"
                pages.append(
                    {
                        "page_number": idx + 1,
                        "section_heading": detect_section_heading(cleaned),
                        "text": cleaned,
                    }
                )
    except Exception as exc:
        return [], f"Unreadable or corrupted PDF '{path.name}': {exc}"

    return pages, None
