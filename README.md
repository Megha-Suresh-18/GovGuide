# GovGuide – ProofPath

**Tagline:** *"Find the Right Scheme. Understand Your Eligibility."*

GovGuide – ProofPath is an evidence-first government scheme discovery and eligibility assistant built with Python Flask, SQLite, PyMuPDF, Sentence Transformers, FAISS, Bootstrap 5, and Gemini API.

## Key Architectural Guarantees

1. **Separate Scheme Components**: All 11 sub-schemes across the 5 official PDFs are modeled individually (never grouped into 5 coarse PDF records).
2. **Unverified Rules Never Used**: Every extracted rule starts with `verified: false` (`verified = 0`). The live eligibility engine strictly returns `Unknown` for unverified rules until an administrator reviews the exact PDF page and supporting quotation in `/admin` and approves them.
3. **Deterministic Rule Engine (Separate from AI)**: Eligibility (`Satisfied`, `Not Satisfied`, `Unknown`) is evaluated by Python rules in `eligibility/`, never guessed by an LLM.
4. **Evidence Map & Source Transparency**: Every condition displays its PDF filename, PDF page number, section reference, and verbatim supporting quotation.
5. **Contradiction & Uncertainty Handling**:
   - **ST National Fellowship (Part-A)**: Science/Engineering monthly stipend is marked `Unknown` pending manual verification of the merged table cell on PDF page 7.
   - **OBC/EBC/DNT Post-Matric**: Class XI–XII eligibility is marked `Unknown` due to the contradiction between Para 5(vi) (p.3) and Para 3(d) Group 4 (p.1).
   - **PwD Free Coaching**: The Rs. 8 lakh parental income ceiling appears only in the summary table (p.6) and not in Section 14.7 (p.28), so it remains `Unknown` until verified from an authoritative source.
   - **PM-USP CSSS**: Class XII percentile (>80th) returns `Unknown` unless explicitly provided; never inferred from percentage marks.
   - **Separate Institute Lists**: ST 252 Notified Institutes and DEPwD 375 Notified Institutes are stored separately and never auto-merged.
   - **Document Currency**: Schemes whose latest validity beyond the PDF date cannot be confirmed display `Verify current status`.

## Project Structure

```text
GovGuide/
├── app.py                     # Flask application & routes
├── config.py                  # Environment-based configuration
├── requirements.txt           # Python dependencies
├── .env.example               # Template for API keys & admin passcode
├── database/
│   ├── db.py                  # SQLite schema & connection helper
│   └── seed_data.py           # 11 separate components, unverified rules, institute lists
├── eligibility/
│   ├── rules.py               # Deterministic condition evaluators
│   └── evaluator.py           # Live engine (skips unverified rules)
├── rag/
│   ├── extract.py             # PyMuPDF text extraction with page numbers
│   ├── chunk.py               # Overlapping chunker retaining metadata
│   ├── embeddings.py          # Sentence Transformers (+ deterministic offline fallback)
│   ├── vector_search.py       # FAISS index build & semantic search
│   ├── ingest.py              # Indexing pipeline for documents/*.pdf
│   └── chatbot.py             # Grounded multilingual RAG assistant (EN/ML/HI)
├── documents/                 # Place official government PDFs here
├── vector_store/              # Persisted FAISS index & chunk metadata
├── templates/                 # Bootstrap 5 HTML templates
├── static/                    # Custom CSS & JS
└── tests/                     # Pytest test suite
```

## Installation & Running Locally (Windows PowerShell)

```powershell
cd C:\Users\megha\.gemini\antigravity\scratch\GovGuide

# 1. Copy environment template and optionally add your Gemini API key
Copy-Item .env.example .env

# 2. Initialize SQLite database & build FAISS index
.\.venv\Scripts\python.exe -m rag.ingest

# 3. Run automated tests
.\.venv\Scripts\pytest.exe -v

# 4. Start the Flask web server
.\.venv\Scripts\python.exe app.py
```

Open `http://127.0.0.1:5000` in your browser.

### Administrator Verification Console

Visit `http://127.0.0.1:5000/admin` and sign in using `ADMIN_PASSCODE` from `.env` (default local demo passcode: `govguide-admin`) to:
- Review each extracted rule with its exact PDF page & verbatim quotation
- Approve verified rules so the live eligibility engine activates them
- Upload official `.pdf` files into `documents/` and trigger PyMuPDF + FAISS indexing
