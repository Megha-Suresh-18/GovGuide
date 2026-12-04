"""SQLite database connection and schema initialization for GovGuide."""

import sqlite3
from pathlib import Path
from config import Config


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Return a SQLite connection with row_factory set to sqlite3.Row."""
    target = Path(db_path) if db_path else Config.DATABASE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS schemes (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    parent_scheme TEXT NOT NULL,
    ministry TEXT NOT NULL,
    scheme_type TEXT NOT NULL,
    short_description TEXT NOT NULL,
    full_description TEXT NOT NULL,
    pdf_filename TEXT NOT NULL,
    pdf_title TEXT NOT NULL,
    pdf_total_pages INTEGER,
    document_currency_status TEXT NOT NULL,
    document_currency_note TEXT NOT NULL,
    official_portal_url TEXT NOT NULL,
    grievance_portal_url TEXT,
    application_procedure_json TEXT NOT NULL,
    benefits_json TEXT NOT NULL,
    required_documents_json TEXT NOT NULL,
    deadlines_json TEXT NOT NULL,
    highlights_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS eligibility_rules (
    id TEXT PRIMARY KEY,
    scheme_id TEXT NOT NULL,
    rule_key TEXT NOT NULL,
    condition_label TEXT NOT NULL,
    rule_type TEXT NOT NULL,
    rule_params_json TEXT NOT NULL,
    pdf_filename TEXT NOT NULL,
    pdf_page TEXT NOT NULL,
    section_ref TEXT NOT NULL,
    supporting_quote TEXT NOT NULL,
    is_contradictory INTEGER NOT NULL DEFAULT 0,
    contradiction_note TEXT,
    verified INTEGER NOT NULL DEFAULT 0,
    verification_status TEXT NOT NULL DEFAULT 'pending',
    verified_by TEXT,
    verified_at TEXT,
    verification_notes TEXT,
    FOREIGN KEY (scheme_id) REFERENCES schemes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS institutes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    list_source TEXT NOT NULL,
    scheme_id TEXT NOT NULL,
    sl_no INTEGER NOT NULL,
    name TEXT NOT NULL,
    location TEXT,
    state TEXT,
    courses TEXT,
    pdf_page INTEGER NOT NULL,
    ocr_confidence_note TEXT,
    manually_verified INTEGER NOT NULL DEFAULT 0,
    verified_by TEXT,
    verified_at TEXT,
    FOREIGN KEY (scheme_id) REFERENCES schemes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS pdf_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scheme_id TEXT NOT NULL,
    pdf_filename TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    section_heading TEXT,
    source_url TEXT,
    chunk_text TEXT NOT NULL,
    is_live_pdf INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS user_profiles (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    profile_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS checklist_progress (
    profile_id TEXT NOT NULL,
    scheme_id TEXT NOT NULL,
    item_key TEXT NOT NULL,
    is_checked INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, scheme_id, item_key)
);

CREATE TABLE IF NOT EXISTS verification_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id TEXT NOT NULL,
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL
);
"""


def init_db(db_path: Path | str | None = None) -> None:
    """Create database tables if they do not exist."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
