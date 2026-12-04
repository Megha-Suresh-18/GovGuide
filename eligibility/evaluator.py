"""Rule-based eligibility evaluation engine for GovGuide.

CRITICAL GUARANTEES:
- Never depends on an LLM to decide eligibility.
- Never uses unverified rules (verified == 0): unverified rules ALWAYS return 'Unknown'.
- Returns one of three statuses per condition: 'Satisfied', 'Not Satisfied', 'Unknown'.
- Never claims 'Officially Eligible': returns 'Potentially Suitable' only when all rules
  are verified and every condition is Satisfied.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from database.db import get_connection
from eligibility.rules import NOT_SATISFIED, SATISFIED, UNKNOWN, evaluate_verified_rule


def evaluate_all_schemes(
    user_profile: dict[str, Any], db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Evaluate user_profile against every separate scheme component in SQLite."""
    conn = get_connection(db_path)
    try:
        schemes = conn.execute("SELECT * FROM schemes ORDER BY rowid ASC").fetchall()
        rules_rows = conn.execute("SELECT * FROM eligibility_rules ORDER BY rowid ASC").fetchall()
    finally:
        conn.close()

    rules_by_scheme: dict[str, list[Any]] = {}
    for row in rules_rows:
        rules_by_scheme.setdefault(row["scheme_id"], []).append(row)

    results: list[dict[str, Any]] = []
    for scheme in schemes:
        scheme_id = scheme["id"]
        scheme_rules = rules_by_scheme.get(scheme_id, [])
        evidence_rows: list[dict[str, Any]] = []

        satisfied_count = 0
        not_satisfied_count = 0
        unknown_count = 0
        unverified_rule_count = 0
        contradiction_count = 0

        for r in scheme_rules:
            is_verified = bool(r["verified"])
            is_contradictory = bool(r["is_contradictory"])
            if is_contradictory:
                contradiction_count += 1

            if not is_verified:
                unverified_rule_count += 1
                unknown_count += 1
                evidence_rows.append(
                    {
                        "rule_id": r["id"],
                        "rule_key": r["rule_key"],
                        "condition": r["condition_label"],
                        "user_value": _preview_user_value(r["rule_type"], r["rule_params_json"], user_profile),
                        "result": UNKNOWN,
                        "explanation": (
                            "Unverified rule — pending manual administrator approval. "
                            "The live eligibility engine never uses unverified rules."
                        ),
                        "rule_verified": False,
                        "verification_status": r["verification_status"],
                        "is_contradictory": is_contradictory,
                        "contradiction_note": r["contradiction_note"],
                        "pdf_filename": r["pdf_filename"],
                        "pdf_page": r["pdf_page"],
                        "section_ref": r["section_ref"],
                        "supporting_quote": r["supporting_quote"],
                    }
                )
                continue

            params = json.loads(r["rule_params_json"])
            status, user_val, explanation = evaluate_verified_rule(r["rule_type"], params, user_profile)

            if status == SATISFIED:
                satisfied_count += 1
            elif status == NOT_SATISFIED:
                not_satisfied_count += 1
            else:
                unknown_count += 1

            evidence_rows.append(
                {
                    "rule_id": r["id"],
                    "rule_key": r["rule_key"],
                    "condition": r["condition_label"],
                    "user_value": user_val,
                    "result": status,
                    "explanation": explanation,
                    "rule_verified": True,
                    "verification_status": r["verification_status"],
                    "is_contradictory": is_contradictory,
                    "contradiction_note": r["contradiction_note"],
                    "pdf_filename": r["pdf_filename"],
                    "pdf_page": r["pdf_page"],
                    "section_ref": r["section_ref"],
                    "supporting_quote": r["supporting_quote"],
                }
            )

        # Overall scheme status classification
        if not_satisfied_count > 0:
            overall_status = "Not Satisfied"
            overall_badge = "danger"
        elif len(scheme_rules) > 0 and unverified_rule_count == 0 and unknown_count == 0:
            overall_status = "Potentially Suitable"
            overall_badge = "success"
        else:
            overall_status = "Unknown / More Information Required"
            overall_badge = "warning"

        results.append(
            {
                "scheme_id": scheme_id,
                "name": scheme["name"],
                "parent_scheme": scheme["parent_scheme"],
                "ministry": scheme["ministry"],
                "scheme_type": scheme["scheme_type"],
                "short_description": scheme["short_description"],
                "official_portal_url": scheme["official_portal_url"],
                "pdf_filename": scheme["pdf_filename"],
                "document_currency_status": scheme["document_currency_status"],
                "document_currency_note": scheme["document_currency_note"],
                "overall_status": overall_status,
                "overall_badge": overall_badge,
                "counts": {
                    "total_rules": len(scheme_rules),
                    "satisfied": satisfied_count,
                    "not_satisfied": not_satisfied_count,
                    "unknown": unknown_count,
                    "unverified_rules": unverified_rule_count,
                    "contradictions": contradiction_count,
                },
                "required_documents": json.loads(scheme["required_documents_json"]),
                "benefits": json.loads(scheme["benefits_json"]),
                "evidence_map": evidence_rows,
            }
        )

    # Sort: Potentially Suitable first, then Unknown / More Information Required, then Not Satisfied
    priority = {
        "Potentially Suitable": 0,
        "Unknown / More Information Required": 1,
        "Not Satisfied": 2,
    }
    results.sort(key=lambda item: (priority.get(item["overall_status"], 3), item["counts"]["not_satisfied"]))
    return results


def evaluate_single_scheme(
    scheme_id: str, user_profile: dict[str, Any], db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Evaluate a single scheme component against user_profile."""
    for item in evaluate_all_schemes(user_profile, db_path=db_path):
        if item["scheme_id"] == scheme_id:
            return item
    return None


def _preview_user_value(rule_type: str, params_json: str, user: dict[str, Any]) -> str:
    """Show the user's supplied value even when a rule is unverified (without evaluating it)."""
    params = json.loads(params_json)
    if rule_type == "nationality_in":
        return user.get("nationality") or "Not provided"
    if rule_type == "community_in":
        val = user.get("community")
        return val if val and val != "not_specified" else "Not provided"
    if rule_type == "max_age":
        return f"{user['age']} years" if user.get("age") not in (None, "") else "Not provided"
    if rule_type in {"max_income", "no_income_limit", "unverified_table_only"}:
        if user.get("is_orphan"):
            return "Orphan supported by guardian"
        inc = user.get("annual_income")
        return f"Rs. {int(float(inc)):,}/yr" if inc not in (None, "") else "Not provided"
    if rule_type == "min_disability":
        st = user.get("disability_status")
        if not st or st == "not_specified":
            return "Not provided"
        if st == "no":
            return "No"
        pct = user.get("disability_percentage")
        return f"Yes ({pct}%)" if pct not in (None, "") else "Yes (% not provided)"
    if rule_type in {"education_in", "obc_education_with_xi_xii_conflict"}:
        edu = user.get("education_level")
        return edu.replace("_", " ").title() if edu else "Not provided"
    if rule_type == "min_marks":
        m = user.get("marks_percentage")
        return f"{m}%" if m not in (None, "") else "Not provided"
    if rule_type == "min_percentile":
        p = user.get("class_12_percentile")
        return f"{p} percentile" if p not in (None, "") else "Not provided"
    if rule_type == "study_mode_in":
        m = user.get("study_mode")
        return m.replace("_", " ").title() if m else "Not provided"
    if rule_type == "not_availing_other":
        v = user.get("availing_other_scholarship")
        if v is None or v == "":
            return "Not provided"
        return "Yes" if v in (True, "yes", "true", "1") else "No"
    if rule_type == "not_employed":
        e = user.get("employment_status")
        return e.replace("_", " ").title() if e else "Not provided"
    if rule_type == "boolean_field":
        field = params.get("field", "")
        v = user.get(field)
        if v is None or v == "":
            return "Not provided"
        return "Yes" if v in (True, "yes", "true", "1") else "No"
    if rule_type == "institute_list_ref":
        src = params.get("list_source")
        if src == "st_top_class_252":
            return f"ST Institute #{user['st_institute_id']}" if user.get("st_institute_id") else "Not specified"
        return f"DEPwD Institute #{user['depwd_institute_id']}" if user.get("depwd_institute_id") else "Not specified"
    return "Not provided"
