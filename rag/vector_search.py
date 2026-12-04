"""FAISS vector store build, persistence, and semantic search."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from config import Config
from database.db import get_connection
from rag.embeddings import embed_texts


def build_faiss_index_from_db(
    db_path: Path | str | None = None,
    index_path: Path | str | None = None,
    meta_path: Path | str | None = None,
    force_fallback_embeddings: bool = False,
) -> dict[str, Any]:
    """Read chunks from SQLite `pdf_chunks`, embed them, and save FAISS index + metadata."""
    idx_file = Path(index_path) if index_path else Config.FAISS_INDEX_PATH
    meta_file = Path(meta_path) if meta_path else Config.FAISS_META_PATH
    idx_file.parent.mkdir(parents=True, exist_ok=True)

    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT c.id, c.scheme_id, s.name AS scheme_name, c.pdf_filename,
                   c.page_number, c.section_heading, c.source_url, c.chunk_text, c.is_live_pdf
            FROM pdf_chunks c
            LEFT JOIN schemes s ON s.id = c.scheme_id
            ORDER BY c.id ASC
            """
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return {"indexed_chunks": 0, "backend": "none", "index_path": str(idx_file)}

    texts = [r["chunk_text"] for r in rows]
    vectors, backend = embed_texts(texts, force_fallback=force_fallback_embeddings)
    dim = vectors.shape[1]

    index = faiss.IndexFlatIP(dim)
    index.add(vectors)
    faiss.write_index(index, str(idx_file))

    metadata = {
        "backend": backend,
        "dimension": int(dim),
        "chunks": [
            {
                "id": r["id"],
                "scheme_id": r["scheme_id"],
                "scheme_name": r["scheme_name"] or r["scheme_id"],
                "pdf_filename": r["pdf_filename"],
                "page_number": r["page_number"],
                "section_heading": r["section_heading"],
                "source_url": r["source_url"],
                "chunk_text": r["chunk_text"],
                "is_live_pdf": bool(r["is_live_pdf"]),
            }
            for r in rows
        ],
    }
    meta_file.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "indexed_chunks": len(rows),
        "backend": backend,
        "dimension": int(dim),
        "index_path": str(idx_file),
    }


def search_similar_chunks(
    query: str,
    top_k: int = 5,
    scheme_id: str | None = None,
    db_path: Path | str | None = None,
    index_path: Path | str | None = None,
    meta_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Search FAISS index for the top-k most relevant document chunks."""
    idx_file = Path(index_path) if index_path else Config.FAISS_INDEX_PATH
    meta_file = Path(meta_path) if meta_path else Config.FAISS_META_PATH

    if not idx_file.exists() or not meta_file.exists():
        build_faiss_index_from_db(
            db_path=db_path, index_path=idx_file, meta_path=meta_file
        )

    if not idx_file.exists() or not meta_file.exists():
        return []

    metadata = json.loads(meta_file.read_text(encoding="utf-8"))
    chunks = metadata.get("chunks", [])
    if not chunks:
        return []

    use_fallback = metadata.get("backend", "").startswith("deterministic-hash")
    q_vec, _ = embed_texts([query], force_fallback=use_fallback)
    if q_vec.shape[1] != int(metadata.get("dimension", q_vec.shape[1])):
        # Rebuild if embedding dimension changed
        build_faiss_index_from_db(db_path=db_path, index_path=idx_file, meta_path=meta_file)
        metadata = json.loads(meta_file.read_text(encoding="utf-8"))
        chunks = metadata.get("chunks", [])
        use_fallback = metadata.get("backend", "").startswith("deterministic-hash")
        q_vec, _ = embed_texts([query], force_fallback=use_fallback)

    index = faiss.read_index(str(idx_file))
    search_k = min(len(chunks), top_k * 4 if scheme_id else top_k)
    scores, indices = index.search(np.asarray(q_vec, dtype="float32"), search_k)

    results: list[dict[str, Any]] = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(chunks):
            continue
        item = dict(chunks[idx])
        if scheme_id and item.get("scheme_id") != scheme_id:
            continue
        item["score"] = round(float(score), 4)
        results.append(item)
        if len(results) >= top_k:
            break

    return results
