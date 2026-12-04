"""Configuration settings for GovGuide - ProofPath."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-govguide-secret-key-change-in-prod")
    DATABASE_PATH = BASE_DIR / "database" / "govguide.db"
    DOCUMENTS_DIR = BASE_DIR / "documents"
    VECTOR_STORE_DIR = BASE_DIR / "vector_store"
    FAISS_INDEX_PATH = VECTOR_STORE_DIR / "govguide.index"
    FAISS_META_PATH = VECTOR_STORE_DIR / "chunks_meta.json"

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    EMBEDDING_MODEL = os.getenv(
        "EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2"
    ).strip()

    # Passcode for administrator rule-verification review screen
    ADMIN_PASSCODE = os.getenv("ADMIN_PASSCODE", "govguide-admin").strip()

    # Chunking parameters
    CHUNK_WORD_SIZE = 320
    CHUNK_WORD_OVERLAP = 60
