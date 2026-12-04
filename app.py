"""GovGuide – ProofPath: Main Flask application."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from config import Config
from database.db import get_connection, init_db
from database.seed_data import seed_database
from eligibility.evaluator import evaluate_all_schemes, evaluate_single_scheme
from rag.chatbot import answer_question
from rag.ingest import index_documents_folder


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db_path = Path(app.config["DATABASE_PATH"])
    init_db(db_path)
    seed_database(db_path)

    def _get_db():
        return get_connection(db_path)

    def _now_iso() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    def _current_profile() -> dict[str, Any]:
        return session.get("user_profile") or {}

    def _profile_id() -> str:
        if "profile_id" not in session:
            session["profile_id"] = str(uuid.uuid4())
        return session["profile_id"]

    def admin_required(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not session.get("is_admin"):
                flash("Please sign in with the administrator passcode to review or verify rules.", "warning")
                return redirect(url_for("admin_panel"))
            return fn(*args, **kwargs)

        return wrapper

    @app.context_processor
    def inject_globals():
        conn = _get_db()
        try:
            stats = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_rules,
                    SUM(CASE WHEN verified = 1 THEN 1 ELSE 0 END) AS verified_rules,
                    SUM(CASE WHEN verified = 0 THEN 1 ELSE 0 END) AS unverified_rules
                FROM eligibility_rules
                """
            ).fetchone()
            scheme_count = conn.execute("SELECT COUNT(*) AS c FROM schemes").fetchone()["c"]
        finally:
            conn.close()
        return {
            "global_stats": {
                "total_schemes": scheme_count,
                "total_rules": stats["total_rules"] or 0,
                "verified_rules": stats["verified_rules"] or 0,
                "unverified_rules": stats["unverified_rules"] or 0,
            },
            "is_admin": bool(session.get("is_admin")),
            "has_profile": bool(_current_profile()),
        }

    # ------------------------------------------------------------------
    # Public Pages
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        conn = _get_db()
        try:
            schemes = conn.execute("SELECT id, name, ministry, scheme_type, document_currency_status FROM schemes ORDER BY rowid").fetchall()
        finally:
            conn.close()
        return render_template("index.html", schemes=schemes)

    @app.route("/profile", methods=["GET", "POST"])
    def profile():
        conn = _get_db()
        try:
            st_institutes = conn.execute(
                "SELECT id, sl_no, name, state FROM institutes WHERE list_source = 'st_top_class_252' ORDER BY sl_no"
            ).fetchall()
            depwd_institutes = conn.execute(
                "SELECT id, sl_no, name, state FROM institutes WHERE list_source = 'depwd_top_class_375' ORDER BY sl_no"
            ).fetchall()
        finally:
            conn.close()

        if request.method == "POST":
            errors: list[str] = []

            def _opt_num(name: str, is_int: bool = False, min_v: float | None = None, max_v: float | None = None):
                raw = (request.form.get(name) or "").strip()
                if not raw:
                    return None
                try:
                    val = int(raw) if is_int else float(raw)
                    if min_v is not None and val < min_v:
                        errors.append(f"{name.replace('_', ' ').title()} must be at least {min_v}.")
                    if max_v is not None and val > max_v:
                        errors.append(f"{name.replace('_', ' ').title()} cannot exceed {max_v}.")
                    return val
                except ValueError:
                    errors.append(f"Please enter a valid number for {name.replace('_', ' ')}.")
                    return None

            age = _opt_num("age", is_int=True, min_v=5, max_v=99)
            annual_income = _opt_num("annual_income", is_int=False, min_v=0)
            marks_percentage = _opt_num("marks_percentage", is_int=False, min_v=0, max_v=100)
            class_12_percentile = _opt_num("class_12_percentile", is_int=False, min_v=0, max_v=100)
            disability_status = (request.form.get("disability_status") or "not_specified").strip()
            disability_percentage = (
                _opt_num("disability_percentage", is_int=False, min_v=0, max_v=100)
                if disability_status == "yes"
                else None
            )

            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template(
                    "profile.html",
                    profile_data=request.form.to_dict(),
                    st_institutes=st_institutes,
                    depwd_institutes=depwd_institutes,
                ), 400

            def _opt_bool(name: str) -> bool | None:
                val = (request.form.get(name) or "").strip().lower()
                if val == "yes":
                    return True
                if val == "no":
                    return False
                return None

            profile_data = {
                "nationality": (request.form.get("nationality") or "").strip(),
                "age": age,
                "state": (request.form.get("state") or "").strip(),
                "district": (request.form.get("district") or "").strip(),
                "annual_income": annual_income,
                "income_type": (request.form.get("income_type") or "gross").strip(),
                "is_orphan": request.form.get("is_orphan") == "yes",
                "education_level": (request.form.get("education_level") or "").strip(),
                "current_course": (request.form.get("current_course") or "").strip(),
                "marks_percentage": marks_percentage,
                "class_12_percentile": class_12_percentile,
                "study_mode": (request.form.get("study_mode") or "").strip(),
                "community": (request.form.get("community") or "not_specified").strip(),
                "disability_status": disability_status,
                "disability_percentage": disability_percentage,
                "employment_status": (request.form.get("employment_status") or "").strip(),
                "availing_other_scholarship": _opt_bool("availing_other_scholarship"),
                "admission_quota": (request.form.get("admission_quota") or "").strip(),
                "st_institute_id": _opt_num("st_institute_id", is_int=True),
                "depwd_institute_id": _opt_num("depwd_institute_id", is_int=True),
                "net_qualified": _opt_bool("net_qualified"),
                "foreign_qs500_offer": _opt_bool("foreign_qs500_offer"),
            }

            pid = _profile_id()
            session["user_profile"] = profile_data

            # Store non-identifying profile attributes for session checklist persistence
            conn = _get_db()
            try:
                conn.execute(
                    """
                    INSERT INTO user_profiles (id, created_at, profile_json)
                    VALUES (?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET profile_json = excluded.profile_json, created_at = excluded.created_at
                    """,
                    (pid, _now_iso(), json.dumps(profile_data, ensure_ascii=False)),
                )
                conn.commit()
            finally:
                conn.close()

            return redirect(url_for("dashboard"))

        return render_template(
            "profile.html",
            profile_data=_current_profile(),
            st_institutes=st_institutes,
            depwd_institutes=depwd_institutes,
        )

    @app.route("/profile/clear", methods=["POST"])
    def clear_profile():
        session.pop("user_profile", None)
        flash("Profile cleared. Unspecified fields now evaluate as Unknown.", "info")
        return redirect(url_for("profile"))

    @app.route("/dashboard")
    def dashboard():
        user_profile = _current_profile()
        evaluations = evaluate_all_schemes(user_profile, db_path=db_path)
        return render_template(
            "dashboard.html",
            evaluations=evaluations,
            profile_data=user_profile,
        )

    @app.route("/scheme/<scheme_id>")
    def scheme_details(scheme_id: str):
        conn = _get_db()
        try:
            scheme = conn.execute("SELECT * FROM schemes WHERE id = ?", (scheme_id,)).fetchone()
        finally:
            conn.close()

        if not scheme:
            abort(404)

        user_profile = _current_profile()
        eval_result = evaluate_single_scheme(scheme_id, user_profile, db_path=db_path)
        pdf_available = (Path(app.config["DOCUMENTS_DIR"]) / scheme["pdf_filename"]).exists()

        return render_template(
            "scheme_details.html",
            scheme=scheme,
            evaluation=eval_result,
            procedure=json.loads(scheme["application_procedure_json"]),
            benefits=json.loads(scheme["benefits_json"]),
            documents=json.loads(scheme["required_documents_json"]),
            deadlines=json.loads(scheme["deadlines_json"]),
            highlights=json.loads(scheme["highlights_json"]),
            pdf_available=pdf_available,
            profile_data=user_profile,
        )

    @app.route("/checklist/<scheme_id>")
    def checklist(scheme_id: str):
        conn = _get_db()
        try:
            scheme = conn.execute("SELECT * FROM schemes WHERE id = ?", (scheme_id,)).fetchone()
            if not scheme:
                abort(404)
            pid = _profile_id()
            progress_rows = conn.execute(
                "SELECT item_key, is_checked FROM checklist_progress WHERE profile_id = ? AND scheme_id = ?",
                (pid, scheme_id),
            ).fetchall()
        finally:
            conn.close()

        checked_map = {r["item_key"]: bool(r["is_checked"]) for r in progress_rows}
        documents = json.loads(scheme["required_documents_json"])
        procedure = json.loads(scheme["application_procedure_json"])
        return render_template(
            "checklist.html",
            scheme=scheme,
            documents=documents,
            procedure=procedure,
            checked_map=checked_map,
        )

    @app.route("/api/checklist/toggle", methods=["POST"])
    def toggle_checklist_item():
        payload = request.get_json(silent=True) or {}
        scheme_id = (payload.get("scheme_id") or "").strip()
        item_key = (payload.get("item_key") or "").strip()
        is_checked = 1 if payload.get("is_checked") else 0
        if not scheme_id or not item_key:
            return jsonify({"error": "scheme_id and item_key are required"}), 400

        pid = _profile_id()
        conn = _get_db()
        try:
            conn.execute(
                """
                INSERT INTO checklist_progress (profile_id, scheme_id, item_key, is_checked, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(profile_id, scheme_id, item_key)
                DO UPDATE SET is_checked = excluded.is_checked, updated_at = excluded.updated_at
                """,
                (pid, scheme_id, item_key, is_checked, _now_iso()),
            )
            conn.commit()
        finally:
            conn.close()
        return jsonify({"ok": True, "is_checked": bool(is_checked)})

    @app.route("/institutes")
    def institutes_view():
        conn = _get_db()
        try:
            st_list = conn.execute(
                "SELECT * FROM institutes WHERE list_source = 'st_top_class_252' ORDER BY sl_no"
            ).fetchall()
            depwd_list = conn.execute(
                "SELECT * FROM institutes WHERE list_source = 'depwd_top_class_375' ORDER BY sl_no"
            ).fetchall()
        finally:
            conn.close()
        return render_template("institutes.html", st_list=st_list, depwd_list=depwd_list)

    @app.route("/documents/<path:filename>")
    def serve_document(filename: str):
        docs_dir = Path(app.config["DOCUMENTS_DIR"])
        target = docs_dir / filename
        if not target.exists() or not target.is_file():
            flash(
                f"Original PDF '{filename}' is not placed in the documents/ folder yet. "
                "Add the official PDF to documents/ or upload it via the Admin Review panel.",
                "warning",
            )
            return redirect(request.referrer or url_for("dashboard"))
        return send_from_directory(str(docs_dir), filename)

    # ------------------------------------------------------------------
    # AI Assistant (RAG + Gemini)
    # ------------------------------------------------------------------
    @app.route("/chatbot")
    def chatbot():
        conn = _get_db()
        try:
            schemes = conn.execute("SELECT id, name FROM schemes ORDER BY rowid").fetchall()
        finally:
            conn.close()
        return render_template(
            "chatbot.html",
            schemes=schemes,
            gemini_configured=bool(app.config.get("GEMINI_API_KEY")),
        )

    @app.route("/api/chat", methods=["POST"])
    def api_chat():
        payload = request.get_json(silent=True) or {}
        question = (payload.get("question") or "").strip()
        language = (payload.get("language") or "en").strip().lower()
        scheme_id = (payload.get("scheme_id") or "").strip() or None

        user_profile = _current_profile()
        eligibility_summary = evaluate_all_schemes(user_profile, db_path=db_path) if user_profile else None

        result = answer_question(
            question=question,
            language=language,
            scheme_id=scheme_id,
            eligibility_summary=eligibility_summary,
            db_path=db_path,
        )
        return jsonify(result)

    # ------------------------------------------------------------------
    # Administrator Review & Verification Screen
    # ------------------------------------------------------------------
    @app.route("/admin", methods=["GET"])
    def admin_panel():
        conn = _get_db()
        try:
            schemes = conn.execute("SELECT * FROM schemes ORDER BY rowid").fetchall()
            rules = conn.execute("SELECT * FROM eligibility_rules ORDER BY scheme_id, rowid").fetchall()
            institutes = conn.execute("SELECT * FROM institutes ORDER BY list_source, sl_no").fetchall()
            audit_logs = conn.execute(
                "SELECT * FROM verification_audit_log ORDER BY id DESC LIMIT 25"
            ).fetchall()
            chunk_counts = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_chunks,
                    SUM(CASE WHEN is_live_pdf = 1 THEN 1 ELSE 0 END) AS live_pdf_chunks
                FROM pdf_chunks
                """
            ).fetchone()
        finally:
            conn.close()

        rules_by_scheme: dict[str, list[Any]] = {}
        for r in rules:
            rules_by_scheme.setdefault(r["scheme_id"], []).append(r)

        docs_dir = Path(app.config["DOCUMENTS_DIR"])
        pdf_files = sorted(p.name for p in docs_dir.glob("*.pdf")) if docs_dir.exists() else []

        return render_template(
            "admin.html",
            schemes=schemes,
            rules_by_scheme=rules_by_scheme,
            institutes=institutes,
            audit_logs=audit_logs,
            chunk_counts=chunk_counts,
            pdf_files=pdf_files,
        )

    @app.route("/admin/login", methods=["POST"])
    def admin_login():
        passcode = (request.form.get("passcode") or "").strip()
        if passcode == app.config["ADMIN_PASSCODE"]:
            session["is_admin"] = True
            flash("Administrator verification mode enabled.", "success")
        else:
            flash("Invalid administrator passcode.", "danger")
        return redirect(url_for("admin_panel"))

    @app.route("/admin/logout", methods=["POST"])
    def admin_logout():
        session.pop("is_admin", None)
        flash("Signed out of administrator mode.", "info")
        return redirect(url_for("admin_panel"))

    @app.route("/admin/rule/<rule_id>/update", methods=["POST"])
    @admin_required
    def admin_update_rule(rule_id: str):
        action = (request.form.get("action") or "").strip()
        notes = (request.form.get("verification_notes") or "").strip()
        actor = (request.form.get("actor_name") or "Administrator").strip() or "Administrator"

        if action not in {"approve", "revoke", "needs_clarification"}:
            flash("Invalid verification action.", "danger")
            return redirect(url_for("admin_panel"))

        verified_val = 1 if action == "approve" else 0
        status_val = {
            "approve": "approved",
            "revoke": "pending",
            "needs_clarification": "needs_clarification",
        }[action]

        conn = _get_db()
        try:
            row = conn.execute("SELECT id, rule_type, rule_params_json FROM eligibility_rules WHERE id = ?", (rule_id,)).fetchone()
            if not row:
                abort(404)

            params = json.loads(row["rule_params_json"])
            # Optional explicit resolution toggles for flagged contradictions/uncertainties
            if action == "approve" and row["rule_type"] == "obc_education_with_xi_xii_conflict":
                if request.form.get("resolve_xi_xii") == "eligible":
                    params["xi_xii_resolved_eligible"] = True
                else:
                    params.pop("xi_xii_resolved_eligible", None)
            if action == "approve" and row["rule_type"] == "unverified_table_only":
                if request.form.get("resolve_table_income") == "authoritative":
                    params["authoritative_verified"] = True
                else:
                    params.pop("authoritative_verified", None)

            conn.execute(
                """
                UPDATE eligibility_rules
                SET verified = ?, verification_status = ?, verified_by = ?,
                    verified_at = ?, verification_notes = ?, rule_params_json = ?
                WHERE id = ?
                """,
                (
                    verified_val,
                    status_val,
                    actor if verified_val else None,
                    _now_iso() if verified_val else None,
                    notes,
                    json.dumps(params, ensure_ascii=False),
                    rule_id,
                ),
            )
            conn.execute(
                """
                INSERT INTO verification_audit_log (rule_id, action, actor, notes, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (rule_id, action, actor, notes, _now_iso()),
            )
            conn.commit()
        finally:
            conn.close()

        flash(f"Rule '{rule_id}' updated to '{status_val}'.", "success")
        return redirect(url_for("admin_panel") + f"#rule-{rule_id}")

    @app.route("/admin/scheme/<scheme_id>/approve-non-contradictory", methods=["POST"])
    @admin_required
    def admin_approve_scheme_clean_rules(scheme_id: str):
        actor = (request.form.get("actor_name") or "Administrator").strip() or "Administrator"
        notes = (request.form.get("verification_notes") or "Batch verified non-contradictory rules after PDF review.").strip()
        conn = _get_db()
        try:
            rows = conn.execute(
                "SELECT id FROM eligibility_rules WHERE scheme_id = ? AND is_contradictory = 0",
                (scheme_id,),
            ).fetchall()
            now = _now_iso()
            for r in rows:
                conn.execute(
                    """
                    UPDATE eligibility_rules
                    SET verified = 1, verification_status = 'approved',
                        verified_by = ?, verified_at = ?, verification_notes = ?
                    WHERE id = ?
                    """,
                    (actor, now, notes, r["id"]),
                )
                conn.execute(
                    """
                    INSERT INTO verification_audit_log (rule_id, action, actor, notes, created_at)
                    VALUES (?, 'batch_approve', ?, ?, ?)
                    """,
                    (r["id"], actor, notes, now),
                )
            conn.commit()
        finally:
            conn.close()
        flash(f"Verified {len(rows)} non-contradictory rules for {scheme_id}. Flagged contradictions remain unverified.", "success")
        return redirect(url_for("admin_panel") + f"#scheme-{scheme_id}")

    @app.route("/admin/institute/<int:inst_id>/verify", methods=["POST"])
    @admin_required
    def admin_verify_institute(inst_id: int):
        new_state = 1 if request.form.get("verified") == "1" else 0
        actor = (request.form.get("actor_name") or "Administrator").strip() or "Administrator"
        conn = _get_db()
        try:
            conn.execute(
                """
                UPDATE institutes
                SET manually_verified = ?, verified_by = ?, verified_at = ?
                WHERE id = ?
                """,
                (new_state, actor if new_state else None, _now_iso() if new_state else None, inst_id),
            )
            conn.commit()
        finally:
            conn.close()
        flash("Institute manual verification updated.", "success")
        return redirect(request.referrer or url_for("institutes_view"))

    @app.route("/admin/upload-and-index", methods=["POST"])
    @admin_required
    def admin_upload_and_index():
        docs_dir = Path(app.config["DOCUMENTS_DIR"])
        docs_dir.mkdir(parents=True, exist_ok=True)
        uploaded = request.files.getlist("pdf_files")
        saved_count = 0
        for file_obj in uploaded:
            if file_obj and file_obj.filename and file_obj.filename.lower().endswith(".pdf"):
                safe_name = secure_filename(file_obj.filename)
                file_obj.save(str(docs_dir / safe_name))
                saved_count += 1

        report = index_documents_folder(
            documents_dir=docs_dir,
            db_path=db_path,
            index_path=app.config.get("FAISS_INDEX_PATH"),
            meta_path=app.config.get("FAISS_META_PATH"),
        )
        if report["errors"]:
            for err in report["errors"]:
                flash(err, "warning")
        flash(
            f"Uploaded {saved_count} PDF(s). Processed {len(report['processed_files'])} live PDF(s); "
            f"FAISS indexed {report['faiss']['indexed_chunks']} total chunks ({report['faiss']['backend']}).",
            "success",
        )
        return redirect(url_for("admin_panel"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
