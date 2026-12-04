"""Offline/admin PDF indexing pipeline: documents/*.pdf -> PyMuPDF -> Chunks -> SQLite -> FAISS."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from config import Config
from database.db import get_connection
from rag.chunk import chunk_pages
from rag.extract import extract_pdf_pages
from rag.vector_search import build_faiss_index_from_db


def _match_scheme_ids_for_pdf(pdf_name: str, first_pages_text: str) -> tuple[str, str]:
    """Identify primary scheme_id and source_url for a PDF placed in documents/."""
    lower_name = pdf_name.lower()
    lower_text = first_pages_text.lower()

    if "tribal" in lower_name or "scheduled tribe" in lower_text:
        if "fellowship" in lower_name or "national fellowship" in lower_text:
            return "st_national_fellowship", "https://fellowship.tribal.gov.in"
        return "st_post_matric", "https://dbttribal.gov.in"
    if "disabilit" in lower_name or "depwd" in lower_name or "benchmark disabilit" in lower_text:
        return "pwd_top_class", "https://depwd.gov.in/"
    if "obc" in lower_name or "ebc" in lower_name or "dnt" in lower_text:
        return "obc_ebc_dnt_post_matric", "https://www.scholarships.gov.in"
    if "pm-usp" in lower_name or "pm_usp" in lower_name or "uchchatar shiksha" in lower_text:
        return "pm_usp_csss", "https://www.scholarships.gov.in"
    return "general_uploaded_pdf", ""


def index_documents_folder(
    documents_dir: Path | str | None = None,
    db_path: Path | str | None = None,
    index_path: Path | str | None = None,
    meta_path: Path | str | None = None,
    force_fallback_embeddings: bool = False,
) -> dict[str, Any]:
    """Extract and index all PDFs found in documents/, then rebuild the FAISS index."""
    docs_path = Path(documents_dir) if documents_dir else Config.DOCUMENTS_DIR
    docs_path.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(docs_path.glob("*.pdf"))
    processed_files: list[dict[str, Any]] = []
    errors: list[str] = []

    if pdf_files:
        conn = get_connection(db_path)
        try:
            for pdf_file in pdf_files:
                pages, err = extract_pdf_pages(pdf_file)
                if err:
                    errors.append(err)
                    continue
                preview_text = "\n".join(p["text"] for p in pages[:3])
                scheme_id, source_url = _match_scheme_ids_for_pdf(pdf_file.name, preview_text)
                chunks = chunk_pages(
                    pages=pages,
                    scheme_id=scheme_id,
                    pdf_filename=pdf_file.name,
                    source_url=source_url,
                    chunk_word_size=Config.CHUNK_WORD_SIZE,
                    overlap_words=Config.CHUNK_WORD_OVERLAP,
                )
                # Replace old live chunks for this PDF filename
                conn.execute("DELETE FROM pdf_chunks WHERE pdf_filename = ? AND is_live_pdf = 1", (pdf_file.name,))
                for ch in chunks:
                    conn.execute(
                        """
                        INSERT INTO pdf_chunks (
                            scheme_id, pdf_filename, page_number, section_heading,
                            source_url, chunk_text, is_live_pdf
                        ) VALUES (?, ?, ?, ?, ?, ?, 1)
                        """,
                        (
                            ch["scheme_id"],
                            ch["pdf_filename"],
                            ch["page_number"],
                            ch["section_heading"],
                            ch["source_url"],
                            ch["chunk_text"],
                        ),
                    )
                processed_files.append(
                    {"filename": pdf_file.name, "pages": len(pages), "chunks": len(chunks), "scheme_id": scheme_id}
                )
            conn.commit()
        finally:
            conn.close()

    faiss_info = build_faiss_index_from_db(
        db_path=db_path,
        index_path=index_path,
        meta_path=meta_path,
        force_fallback_embeddings=force_fallback_embeddings,
    )
    return {
        "pdf_files_found": len(pdf_files),
        "processed_files": processed_files,
        "errors": errors,
        "faiss": faiss_info,
    }


if __name__ == "__main__":
    from database.seed_data import seed_database

    seed_database()
    report = index_documents_folder()
    print(report)
