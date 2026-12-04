"""Integration tests for Flask routes, PDF error handling, FAISS search, and admin verification."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from rag.extract import extract_pdf_pages
from rag.vector_search import build_faiss_index_from_db, search_similar_chunks


def test_flask_pages_and_admin_verification_flow(tmp_path: Path):
    db_path = tmp_path / "app_test.db"
    idx_path = tmp_path / "test.index"
    meta_path = tmp_path / "test_meta.json"
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()

    flask_app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": db_path,
            "FAISS_INDEX_PATH": idx_path,
            "FAISS_META_PATH": meta_path,
            "DOCUMENTS_DIR": docs_dir,
            "ADMIN_PASSCODE": "test-pass",
        }
    )
    client = flask_app.test_client()

    # 1. Landing page & profile submission
    assert client.get("/").status_code == 200
    assert client.get("/profile").status_code == 200
    assert client.get("/institutes").status_code == 200
    assert client.get("/chatbot").status_code == 200

    resp = client.post(
        "/profile",
        data={
            "nationality": "Indian",
            "age": "21",
            "annual_income": "150000",
            "income_type": "gross",
            "education_level": "undergraduate",
            "study_mode": "regular_full_time",
            "community": "ST",
            "disability_status": "no",
            "availing_other_scholarship": "no",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Unknown / More Information Required" in resp.data

    # 2. Admin sign-in and verify a scheme's non-contradictory rules
    client.post("/admin/login", data={"passcode": "test-pass"}, follow_redirects=True)
    resp_verify = client.post(
        "/admin/scheme/st_national_scholarship/approve-non-contradictory",
        data={"actor_name": "Tester"},
        follow_redirects=True,
    )
    assert resp_verify.status_code == 200
    assert b"verified: true" in resp_verify.data

    # 3. Scheme details & checklist
    assert client.get("/scheme/st_national_scholarship").status_code == 200
    assert client.get("/checklist/st_national_scholarship").status_code == 200
    toggle_resp = client.post(
        "/api/checklist/toggle",
        json={"scheme_id": "st_national_scholarship", "item_key": "doc_1", "is_checked": True},
    )
    assert toggle_resp.status_code == 200
    assert toggle_resp.get_json()["is_checked"] is True

    # 4. Build FAISS index with fallback embeddings and test chatbot API
    build_faiss_index_from_db(
        db_path=db_path,
        index_path=idx_path,
        meta_path=meta_path,
        force_fallback_embeddings=True,
    )
    hits = search_similar_chunks(
        "income limit 6 lakh gross",
        top_k=3,
        db_path=db_path,
        index_path=idx_path,
        meta_path=meta_path,
    )
    assert len(hits) > 0


def test_missing_and_corrupted_pdf_error_handling(tmp_path: Path):
    pages, err = extract_pdf_pages(tmp_path / "missing.pdf")
    assert pages == []
    assert err is not None and "not found" in err.lower()

    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_text("not a real pdf", encoding="utf-8")
    pages2, err2 = extract_pdf_pages(bad_pdf)
    assert pages2 == []
    assert err2 is not None and "unreadable" in err2.lower()
