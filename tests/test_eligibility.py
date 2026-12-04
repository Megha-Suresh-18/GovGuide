"""Unit tests for the deterministic rule-based eligibility engine and verification constraints."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.db import get_connection
from database.seed_data import seed_database
from eligibility.evaluator import evaluate_all_schemes, evaluate_single_scheme


def _setup_test_db(tmp_path: Path, verify_non_contradictory: bool = False) -> Path:
    db_file = tmp_path / "test_govguide.db"
    seed_database(db_file, reset=True)
    if verify_non_contradictory:
        conn = get_connection(db_file)
        conn.execute(
            "UPDATE eligibility_rules SET verified = 1, verification_status = 'approved' WHERE is_contradictory = 0"
        )
        conn.commit()
        conn.close()
    return db_file


def test_all_seeded_rules_start_unverified_and_engine_never_uses_unverified_rules(tmp_path: Path):
    db_file = _setup_test_db(tmp_path, verify_non_contradictory=False)
    conn = get_connection(db_file)
    total = conn.execute("SELECT COUNT(*) AS c FROM eligibility_rules").fetchone()["c"]
    verified = conn.execute("SELECT COUNT(*) AS c FROM eligibility_rules WHERE verified = 1").fetchone()["c"]
    schemes_count = conn.execute("SELECT COUNT(*) AS c FROM schemes").fetchone()["c"]
    conn.close()

    assert schemes_count == 11
    assert total > 0
    assert verified == 0

    profile = {
        "nationality": "Indian",
        "age": 22,
        "annual_income": 100000,
        "income_type": "gross",
        "education_level": "postgraduate",
        "marks_percentage": 75,
        "study_mode": "regular_full_time",
        "community": "ST",
        "disability_status": "yes",
        "disability_percentage": 50,
        "availing_other_scholarship": False,
    }
    results = evaluate_all_schemes(profile, db_path=db_file)
    for res in results:
        assert res["overall_status"] == "Unknown / More Information Required"
        assert res["counts"]["satisfied"] == 0
        assert res["counts"]["not_satisfied"] == 0
        for ev in res["evidence_map"]:
            assert ev["result"] == "Unknown"
            assert ev["rule_verified"] is False


def test_st_fellowship_sci_engg_stipend_is_unknown_and_potentially_suitable_when_verified(tmp_path: Path):
    db_file = _setup_test_db(tmp_path, verify_non_contradictory=True)
    profile = {
        "nationality": "Indian",
        "age": 26,
        "annual_income": 900000,  # ST Fellowship has NO income criteria
        "education_level": "phd",
        "marks_percentage": 62.0,
        "study_mode": "regular_full_time",
        "community": "ST",
        "availing_other_scholarship": False,
    }
    res = evaluate_single_scheme("st_national_fellowship", profile, db_path=db_file)
    assert res is not None
    assert res["overall_status"] == "Potentially Suitable"
    assert "Officially Eligible" not in res["overall_status"]

    sci_benefits = [b for b in res["benefits"] if "Science / Engineering" in b["component"] and "Stipend" in b["component"]]
    assert len(sci_benefits) == 2
    for b in sci_benefits:
        assert "Unknown" in b["amount"]


def test_pm_usp_percentile_never_inferred_from_marks_and_requires_gross_income(tmp_path: Path):
    db_file = _setup_test_db(tmp_path, verify_non_contradictory=True)

    # High percentage marks (95%) WITHOUT percentile must return Unknown for percentile
    profile_no_pct = {
        "annual_income": 300000,
        "income_type": "gross",
        "education_level": "undergraduate",
        "marks_percentage": 95.0,
        "class_12_percentile": None,
        "study_mode": "regular_full_time",
        "availing_other_scholarship": False,
    }
    res = evaluate_single_scheme("pm_usp_csss", profile_no_pct, db_path=db_file)
    pct_row = next(r for r in res["evidence_map"] if r["rule_key"] == "class_12_percentile")
    assert pct_row["result"] == "Unknown"
    assert res["overall_status"] == "Unknown / More Information Required"

    # Net/taxable income must return Unknown where gross income is explicitly required
    profile_net_income = dict(profile_no_pct, class_12_percentile=88.0, income_type="net_taxable")
    res_net = evaluate_single_scheme("pm_usp_csss", profile_net_income, db_path=db_file)
    inc_row = next(r for r in res_net["evidence_map"] if r["rule_key"] == "income")
    assert inc_row["result"] == "Unknown"


def test_obc_class_xi_xii_contradiction_and_free_coaching_income_remain_unknown(tmp_path: Path):
    db_file = _setup_test_db(tmp_path, verify_non_contradictory=False)
    # Even if an admin approves the rules without resolving the conflict toggles
    conn = get_connection(db_file)
    conn.execute("UPDATE eligibility_rules SET verified = 1, verification_status = 'approved'")
    conn.commit()
    conn.close()

    profile = {
        "nationality": "Indian",
        "annual_income": 200000,
        "income_type": "gross",
        "education_level": "class_11_12",
        "study_mode": "regular_full_time",
        "community": "OBC",
        "disability_status": "yes",
        "disability_percentage": 50,
        "availing_other_scholarship": False,
    }
    obc_res = evaluate_single_scheme("obc_ebc_dnt_post_matric", profile, db_path=db_file)
    obc_edu = next(r for r in obc_res["evidence_map"] if r["rule_key"] == "education_level")
    assert obc_edu["result"] == "Unknown"
    assert obc_res["overall_status"] == "Unknown / More Information Required"

    fc_res = evaluate_single_scheme("pwd_free_coaching", profile, db_path=db_file)
    fc_inc = next(r for r in fc_res["evidence_map"] if r["rule_key"] == "income")
    assert fc_inc["result"] == "Unknown"
    assert fc_res["overall_status"] == "Unknown / More Information Required"


def test_separate_institute_lists_and_st_post_matric_exclusion(tmp_path: Path):
    db_file = _setup_test_db(tmp_path, verify_non_contradictory=True)
    conn = get_connection(db_file)
    st_inst = conn.execute(
        "SELECT id FROM institutes WHERE list_source = 'st_top_class_252' LIMIT 1"
    ).fetchone()
    depwd_inst = conn.execute(
        "SELECT id FROM institutes WHERE list_source = 'depwd_top_class_375' LIMIT 1"
    ).fetchone()
    assert st_inst is not None and depwd_inst is not None
    conn.close()

    # Student admitted in ST 252 Top Class Institute is excluded from ST Post-Matric
    profile = {
        "community": "ST",
        "annual_income": 150000,
        "income_type": "gross",
        "education_level": "undergraduate",
        "study_mode": "regular_full_time",
        "availing_other_scholarship": False,
        "st_institute_id": st_inst["id"],
        "admission_quota": "merit",
    }
    st_pm = evaluate_single_scheme("st_post_matric", profile, db_path=db_file)
    assert st_pm["overall_status"] == "Not Satisfied"

    st_tc = evaluate_single_scheme("st_national_scholarship", profile, db_path=db_file)
    assert st_tc["overall_status"] == "Potentially Suitable"
