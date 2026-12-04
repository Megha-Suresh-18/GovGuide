"""Evidence-grounded multilingual AI assistant using FAISS retrieval and Gemini API."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from config import Config
from rag.vector_search import search_similar_chunks

logger = logging.getLogger(__name__)

LANGUAGE_LABELS = {
    "en": "English",
    "ml": "Malayalam",
    "hi": "Hindi",
}


def _build_system_prompt(language: str) -> str:
    lang_name = LANGUAGE_LABELS.get(language, "English")
    return (
        "You are GovGuide – ProofPath, an evidence-based Indian government scheme assistant.\n"
        f"Respond clearly in {lang_name}.\n"
        "STRICT RULES:\n"
        "1. Answer ONLY using the retrieved official PDF passages and the rule-engine summary supplied below.\n"
        "2. Do NOT invent eligibility rules, financial benefits, deadlines, portal URLs, or page numbers.\n"
        "3. Never override or contradict the deterministic rule-engine classification.\n"
        "4. Never claim a user is 'officially eligible'; say 'Potentially Suitable' when verified rules are satisfied.\n"
        "5. If any rule is unverified, contradictory (such as OBC Class XI-XII), or missing from the retrieved context "
        "(such as ST Fellowship Science/Engg stipend on p.7 or Free Coaching Rs. 8L income beyond summary table), "
        "explicitly state that it is 'Unknown / Pending Verification' or not verified in the uploaded PDFs.\n"
        "6. Cite the exact Scheme Name, PDF filename, and Page number from the supplied evidence.\n"
    )


def _format_context(
    chunks: list[dict[str, Any]], eligibility_summary: list[dict[str, Any]] | None
) -> str:
    lines = ["=== RETRIEVED OFFICIAL DOCUMENT PASSAGES ==="]
    for i, ch in enumerate(chunks, start=1):
        lines.append(
            f"[Source {i}] Scheme: {ch.get('scheme_name')} | PDF: {ch.get('pdf_filename')} | "
            f"Page: {ch.get('page_number')} | Section: {ch.get('section_heading')}\n"
            f"Text: {ch.get('chunk_text')}\n"
        )

    if eligibility_summary:
        lines.append("=== DETERMINISTIC RULE-ENGINE SUMMARY FOR CURRENT USER PROFILE ===")
        for s in eligibility_summary:
            c = s["counts"]
            lines.append(
                f"- {s['name']}: Overall Status = {s['overall_status']} "
                f"(Satisfied: {c['satisfied']}, Not Satisfied: {c['not_satisfied']}, "
                f"Unknown: {c['unknown']}, Unverified Rules: {c['unverified_rules']})"
            )
    return "\n".join(lines)


def _extractive_fallback_answer(
    question: str,
    language: str,
    chunks: list[dict[str, Any]],
    eligibility_summary: list[dict[str, Any]] | None,
    llm_note: str,
) -> str:
    """Return a strictly grounded extractive answer without hallucinating when Gemini API is unavailable."""
    headers = {
        "en": (
            "Here is what could be verified from the retrieved official scheme passages:",
            "Deterministic Eligibility Engine Summary:",
            "Information not found in retrieved passages? Check the Scheme Details page or official portal.",
        ),
        "ml": (
            "ഔദ്യോഗിക പദ്ധതി രേഖകളിൽ നിന്ന് കണ്ടെത്തിയ വിവരങ്ങൾ താഴെ നൽകുന്നു:",
            "യോഗ്യതാ എഞ്ചിൻ ഫലം (Rule-Based Summary):",
            "രേഖകളിൽ ഇല്ലാത്ത വിവരങ്ങൾക്കായി ഔദ്യോഗിക പോർട്ടൽ പരിശോധിക്കുക.",
        ),
        "hi": (
            "आधिकारिक योजना दस्तावेजों से प्राप्त प्रमाण-आधारित जानकारी नीचे दी गई है:",
            "नियम-आधारित पात्रता इंजन सारांश:",
            "यदि कोई जानकारी दस्तावेज़ में नहीं मिली, तो कृपया आधिकारिक पोर्टल पर सत्यापित करें।",
        ),
    }
    intro, engine_hdr, footer = headers.get(language, headers["en"])

    parts = [intro, ""]
    if not chunks:
        parts.append("No matching passages were found in the indexed official documents for your query.")
    else:
        for i, ch in enumerate(chunks, start=1):
            parts.append(
                f"{i}. **{ch['scheme_name']}** ({ch['pdf_filename']}, Page {ch['page_number']} - {ch['section_heading']}):\n"
                f"   {ch['chunk_text']}"
            )

    if eligibility_summary:
        parts.extend(["", f"**{engine_hdr}**"])
        for item in eligibility_summary[:5]:
            c = item["counts"]
            parts.append(
                f"- {item['name']}: **{item['overall_status']}** "
                f"(Satisfied: {c['satisfied']}, Not Satisfied: {c['not_satisfied']}, Unknown: {c['unknown']})"
            )

    parts.extend(["", f"_{footer}_", f"_({llm_note})_"])
    return "\n".join(parts)


def answer_question(
    question: str,
    language: str = "en",
    scheme_id: str | None = None,
    eligibility_summary: list[dict[str, Any]] | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Retrieve evidence from FAISS and generate a grounded answer via Gemini API (or extractive fallback)."""
    clean_q = (question or "").strip()
    if not clean_q:
        return {
            "answer": "Please enter a question about eligibility, documents, benefits, or application steps.",
            "citations": [],
            "used_llm": False,
        }

    chunks = search_similar_chunks(
        query=clean_q,
        top_k=5,
        scheme_id=scheme_id or None,
        db_path=db_path,
    )

    citations = [
        {
            "scheme_id": ch["scheme_id"],
            "scheme_name": ch["scheme_name"],
            "pdf_filename": ch["pdf_filename"],
            "page_number": ch["page_number"],
            "section_heading": ch["section_heading"],
            "source_url": ch.get("source_url") or "",
            "excerpt": ch["chunk_text"][:280] + ("..." if len(ch["chunk_text"]) > 280 else ""),
            "score": ch.get("score", 0.0),
        }
        for ch in chunks
    ]

    if not Config.GEMINI_API_KEY:
        answer = _extractive_fallback_answer(
            clean_q,
            language,
            chunks,
            eligibility_summary,
            "Extractive evidence mode active: set GEMINI_API_KEY in .env to enable Gemini natural-language synthesis.",
        )
        return {"answer": answer, "citations": citations, "used_llm": False}

    try:
        from google import genai

        client = genai.Client(api_key=Config.GEMINI_API_KEY)
        context_block = _format_context(chunks, eligibility_summary)
        prompt = (
            f"{_build_system_prompt(language)}\n\n"
            f"{context_block}\n\n"
            f"User Question: {clean_q}"
        )
        response = client.models.generate_content(
            model=Config.GEMINI_MODEL,
            contents=prompt,
        )
        text = (response.text or "").strip()
        if not text:
            raise ValueError("Empty response from Gemini API.")
        return {"answer": text, "citations": citations, "used_llm": True}
    except Exception as exc:
        logger.warning("Gemini API call failed (%s); falling back to extractive evidence.", exc)
        answer = _extractive_fallback_answer(
            clean_q,
            language,
            chunks,
            eligibility_summary,
            f"Gemini API unavailable ({type(exc).__name__}); showing verified retrieved passages.",
        )
        return {"answer": answer, "citations": citations, "used_llm": False}
