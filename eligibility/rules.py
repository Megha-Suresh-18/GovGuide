"""Pure deterministic rule evaluators for verified scheme eligibility conditions."""

from __future__ import annotations

from typing import Any

SATISFIED = "Satisfied"
NOT_SATISFIED = "Not Satisfied"
UNKNOWN = "Unknown"


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def evaluate_verified_rule(
    rule_type: str, params: dict[str, Any], user: dict[str, Any]
) -> tuple[str, str, str]:
    """Evaluate a single VERIFIED rule against a user profile.

    Returns:
        (status, user_display_value, explanation)
        where status is one of: 'Satisfied', 'Not Satisfied', 'Unknown'.
    """
    if rule_type == "nationality_in":
        nat = (user.get("nationality") or "").strip()
        if not nat:
            return UNKNOWN, "Not provided", "Nationality was not provided."
        allowed = [a.lower() for a in params.get("allowed", [])]
        if nat.lower() in allowed:
            return SATISFIED, nat, f"Nationality '{nat}' meets the requirement."
        return NOT_SATISFIED, nat, f"Scheme is open only to {', '.join(params.get('allowed', []))}."

    if rule_type == "community_in":
        comm = (user.get("community") or "").strip()
        if not comm or comm.lower() == "not_specified":
            return UNKNOWN, "Not provided", "Community/category was not provided."
        allowed = [a.upper() for a in params.get("allowed", [])]
        if comm.upper() in allowed:
            return SATISFIED, comm.upper(), f"Community '{comm.upper()}' is covered by this scheme."
        return NOT_SATISFIED, comm.upper(), f"Scheme covers {', '.join(allowed)} categories only."

    if rule_type == "max_age":
        age = _to_int(user.get("age"))
        if age is None:
            return UNKNOWN, "Not provided", "Age was not provided."
        strict_below = params.get("strict_below")
        cutoff_note = params.get("cutoff_note", "")
        if strict_below is not None:
            if age < int(strict_below):
                return SATISFIED, f"{age} years", f"Age {age} is below {strict_below} years ({cutoff_note})."
            return NOT_SATISFIED, f"{age} years", f"Age {age} is not below {strict_below} years ({cutoff_note})."
        max_age = int(params["max_age"])
        if age <= max_age:
            return SATISFIED, f"{age} years", f"Age {age} is within maximum limit of {max_age} years ({cutoff_note})."
        return NOT_SATISFIED, f"{age} years", f"Age {age} exceeds maximum limit of {max_age} years ({cutoff_note})."

    if rule_type == "no_income_limit":
        income = _to_float(user.get("annual_income"))
        display = f"Rs. {int(income):,}/yr" if income is not None else "Not provided (not required)"
        return SATISFIED, display, "This scheme has no parental/family income ceiling."

    if rule_type == "unverified_table_only":
        if params.get("authoritative_verified"):
            ceiling = float(params.get("table_ceiling", 800000))
            income = _to_float(user.get("annual_income"))
            if income is None:
                return UNKNOWN, "Not provided", "Annual family income was not provided."
            if income <= ceiling:
                return SATISFIED, f"Rs. {int(income):,}/yr", f"Income is within Rs. {int(ceiling):,}/annum."
            return NOT_SATISFIED, f"Rs. {int(income):,}/yr", f"Income exceeds Rs. {int(ceiling):,}/annum."
        income = _to_float(user.get("annual_income"))
        display = f"Rs. {int(income):,}/yr" if income is not None else "Not provided"
        return (
            UNKNOWN,
            display,
            "Income ceiling (Rs. 8 lakh in summary table only, omitted from Sec 14.7) remains Unknown until verified from an authoritative source.",
        )

    if rule_type == "max_income":
        if params.get("orphan_exempt") and user.get("is_orphan") is True:
            return SATISFIED, "Orphan supported by guardian", "Income criteria do not apply to an orphan supported by a guardian."
        income = _to_float(user.get("annual_income"))
        if income is None:
            return UNKNOWN, "Not provided", "Annual family/parental income was not provided."
        income_type = (user.get("income_type") or "gross").strip().lower()
        max_income = float(params["max_income"])
        if params.get("requires_gross") and income_type == "net_taxable":
            return (
                UNKNOWN,
                f"Rs. {int(income):,}/yr (Net/Taxable)",
                f"This guideline explicitly defines the Rs. {int(max_income):,} limit using GROSS income without Income Tax Act deductions; taxable/net income cannot be substituted.",
            )
        if income <= max_income:
            kind_note = "gross" if params.get("requires_gross") else "annual"
            return SATISFIED, f"Rs. {int(income):,}/yr ({kind_note})", f"Reported income is within the Rs. {int(max_income):,}/annum limit."
        return NOT_SATISFIED, f"Rs. {int(income):,}/yr", f"Reported income exceeds this scheme's Rs. {int(max_income):,}/annum ceiling."

    if rule_type == "min_disability":
        status_flag = (user.get("disability_status") or "").strip().lower()
        if not status_flag or status_flag == "not_specified":
            return UNKNOWN, "Not provided", "Disability status was not provided."
        if status_flag == "no":
            return NOT_SATISFIED, "No benchmark disability", "Scheme requires benchmark disability (>= 40%)."
        pct = _to_float(user.get("disability_percentage"))
        if pct is None:
            return UNKNOWN, "Yes (percentage not provided)", "Disability percentage was not provided to verify >= 40% benchmark disability."
        min_pct = float(params.get("min_disability_pct", 40))
        if pct >= min_pct:
            return SATISFIED, f"{pct:g}%", f"Disability percentage ({pct:g}%) meets the >= {min_pct:g}% benchmark requirement."
        return NOT_SATISFIED, f"{pct:g}%", f"Disability percentage ({pct:g}%) is below {min_pct:g}%."

    if rule_type == "education_in":
        edu = (user.get("education_level") or "").strip()
        if not edu:
            return UNKNOWN, "Not provided", "Current education level was not provided."
        if params.get("exclude_top_class_st") and user.get("st_institute_id"):
            return (
                NOT_SATISFIED,
                f"{edu} (ST 252 Top Class Institute selected)",
                "Students admitted to the 252 ST Top Class Institutes are excluded from ST Post-Matric Scholarship to avoid duplication (Para 3.2 Note 1).",
            )
        allowed = params.get("allowed", [])
        if edu in allowed:
            return SATISFIED, edu.replace("_", " ").title(), "Education level matches covered courses."
        return NOT_SATISFIED, edu.replace("_", " ").title(), "Current education level is outside the courses covered by this scheme."

    if rule_type == "obc_education_with_xi_xii_conflict":
        edu = (user.get("education_level") or "").strip()
        if not edu:
            return UNKNOWN, "Not provided", "Current education level was not provided."
        ambiguous = params.get("ambiguous_conflict", ["class_11_12"])
        if edu in ambiguous and not params.get("xi_xii_resolved_eligible"):
            return (
                UNKNOWN,
                "Class XI / XII",
                "Contradiction in PDF: Para 3(d) Group 4 (p.1) includes Class XI & XII, whereas Para 5(vi) (p.3) excludes XI/XII continuous school courses. Left as Unknown until resolved.",
            )
        allowed_clear = params.get("allowed_clear", [])
        if edu in allowed_clear or (edu in ambiguous and params.get("xi_xii_resolved_eligible")):
            return SATISFIED, edu.replace("_", " ").title(), "Education level matches covered post-matric courses."
        return NOT_SATISFIED, edu.replace("_", " ").title(), "Education level is not covered under post-matric courses."

    if rule_type == "min_marks":
        marks = _to_float(user.get("marks_percentage"))
        if marks is None:
            return UNKNOWN, "Not provided", "Qualifying academic marks percentage was not provided."
        min_marks = float(params["min_marks"])
        if marks >= min_marks:
            return SATISFIED, f"{marks:g}%", f"Marks ({marks:g}%) meet the minimum {min_marks:g}% requirement."
        return NOT_SATISFIED, f"{marks:g}%", f"Marks ({marks:g}%) are below the minimum {min_marks:g}% requirement."

    if rule_type == "min_percentile":
        # CRITICAL Instruction 6: NEVER calculate percentile from marks alone!
        pct = _to_float(user.get("class_12_percentile"))
        if pct is None:
            return (
                UNKNOWN,
                "Not provided",
                "Class XII Board percentile was not provided. Per guidelines, percentile is never estimated from percentage marks.",
            )
        threshold = float(params.get("min_percentile", 80.0))
        if params.get("strict_greater", True):
            if pct > threshold:
                return SATISFIED, f"{pct:g} percentile", f"Class XII percentile ({pct:g}) is above the {threshold:g}th percentile."
            return NOT_SATISFIED, f"{pct:g} percentile", f"Class XII percentile ({pct:g}) is not above the {threshold:g}th percentile."
        if pct >= threshold:
            return SATISFIED, f"{pct:g} percentile", f"Class XII percentile ({pct:g}) meets the {threshold:g}th percentile."
        return NOT_SATISFIED, f"{pct:g} percentile", f"Class XII percentile ({pct:g}) is below the {threshold:g}th percentile."

    if rule_type == "study_mode_in":
        mode = (user.get("study_mode") or "").strip()
        if not mode:
            return UNKNOWN, "Not provided", "Mode of study (regular vs distance/part-time) was not provided."
        if mode in params.get("allowed", []):
            return SATISFIED, mode.replace("_", " ").title(), "Mode of study is permitted under this scheme."
        return NOT_SATISFIED, mode.replace("_", " ").title(), "This mode of study is not eligible under this scheme."

    if rule_type == "not_availing_other":
        val = user.get("availing_other_scholarship")
        if val is None or val == "":
            return UNKNOWN, "Not provided", "Whether availing another scholarship/fellowship was not provided."
        if val is False or str(val).lower() in {"no", "false", "0"}:
            return SATISFIED, "No", "Not availing any other conflicting government scholarship/fellowship."
        return NOT_SATISFIED, "Yes", "Scheme does not allow simultaneously holding another government scholarship/stipend."

    if rule_type == "not_employed":
        emp = (user.get("employment_status") or "").strip().lower()
        if not emp:
            return UNKNOWN, "Not provided", "Employment status was not provided."
        if emp in {"govt_or_univ_employee"}:
            return NOT_SATISFIED, "Govt/University Employee", params.get("strict_note", "Employees are excluded.")
        if emp in {"unemployed", "student", "student_not_employed"}:
            return SATISFIED, "Not employed", "Applicant is not an excluded institutional/government employee."
        return UNKNOWN, emp.replace("_", " ").title(), "Verify whether current employment falls under excluded University/College/Govt categories."

    if rule_type == "boolean_field":
        field = params["field"]
        val = user.get(field)
        if val is None or val == "":
            return UNKNOWN, "Not provided", f"Information for '{field}' was not provided."
        if val is True or str(val).lower() in {"yes", "true", "1"}:
            return SATISFIED, "Yes", "Condition confirmed by user input."
        return NOT_SATISFIED, "No", "Condition not met based on user input."

    if rule_type == "institute_list_ref":
        list_source = params["list_source"]
        quota = (user.get("admission_quota") or "").strip().lower()
        if list_source == "st_top_class_252":
            if quota == "management":
                return NOT_SATISFIED, "Management Quota", "Students admitted in Management quota in a private institute are not eligible (Para 2.4)."
            inst_id = user.get("st_institute_id")
            if not inst_id:
                return UNKNOWN, "Not specified", "Confirm whether admitted on merit to one of the 252 ST Top Class Notified Institutes (kept separate from DEPwD list)."
            return SATISFIED, f"Selected ST Annexure-I Institute (#{inst_id})", "Selected from the separate ST 252 Notified Institutes list (subject to institute/document verification)."
        if list_source == "depwd_top_class_375":
            inst_id = user.get("depwd_institute_id")
            if not inst_id:
                return UNKNOWN, "Not specified", "Confirm whether enrolled in a DEPwD Annexure-I Notified Institute of Excellence (kept separate from ST list)."
            return SATISFIED, f"Selected DEPwD Annexure-I Institute (#{inst_id})", "Selected from the separate DEPwD Notified Institutes list (subject to institute verification)."

    return UNKNOWN, "Not evaluated", f"Unhandled rule type: {rule_type}."
