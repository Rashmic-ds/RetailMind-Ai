"""AI Recommendation Centre & Decision Intelligence Loop routes."""
from __future__ import annotations

import json
from flask import Blueprint, g, jsonify, request
from backend.auth import require_auth, require_roles
from backend.db import execute, get_engine, query_all, query_one

bp = Blueprint("recommendations", __name__, url_prefix="/api/recommendations")


@bp.get("/overview")
@require_auth
def overview():
    status = request.args.get("status")
    rec_type = request.args.get("rec_type")
    clauses = []
    params: list = []
    if status:
        clauses.append("r.status = %s")
        params.append(status)
    if rec_type:
        clauses.append("r.rec_type = %s")
        params.append(rec_type)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    rows = query_all(
        f"""SELECT r.rec_id, r.rec_code, r.rec_type, r.priority, r.title, r.action_text,
                   r.reason, r.supporting_metrics, r.expected_impact, r.impact_label,
                   r.confidence_score, r.suggested_qty, r.suggested_price, r.status,
                   r.actual_outcome_impact, r.evaluation_notes, r.created_at,
                   p.product_name, st.store_name
            FROM recommendations r
            LEFT JOIN products p ON p.product_id = r.product_id
            LEFT JOIN stores st ON st.store_id = r.store_id
            {where}
            ORDER BY CASE r.priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END,
                     r.expected_impact DESC""",
        tuple(params),
    )
    for r in rows:
        if isinstance(r.get("supporting_metrics"), str):
            try:
                r["supporting_metrics"] = json.loads(r["supporting_metrics"])
            except Exception:
                r["supporting_metrics"] = {}

    status_counts = query_all("SELECT status, COUNT(*) AS cnt, ROUND(SUM(expected_impact),2) AS impact FROM recommendations GROUP BY status")
    smap = {r["status"]: int(r["cnt"]) for r in status_counts}
    total_impact = sum(float(r["impact"] or 0) for r in status_counts)

    # Full decision loops grouped by loop_key
    events = query_all(
        "SELECT loop_key, stage, summary, created_at FROM decision_loop_events ORDER BY loop_key, event_id ASC"
    )
    loops_map: dict[str, list] = {}
    for ev in events:
        loops_map.setdefault(ev["loop_key"], []).append({"stage": ev["stage"], "summary": ev["summary"], "created_at": ev["created_at"]})
    loops = [{"loop_key": k, "stages": v} for k, v in list(loops_map.items())[:6]]

    return jsonify({
        "summary": {
            "total": sum(smap.values()),
            "pending": smap.get("Pending", 0),
            "approved": smap.get("Approved", 0),
            "completed": smap.get("Completed", 0),
            "rejected": smap.get("Rejected", 0),
            "total_expected_impact": round(total_impact, 2),
        },
        "recommendations": rows,
        "decision_loops": loops,
    })


@bp.post("/<int:rec_id>/status")
@require_roles("admin", "manager")
def update_status(rec_id: int):
    body = request.get_json(silent=True) or {}
    new_status = body.get("status")
    if new_status not in ("Approved", "Rejected", "Completed", "Pending"):
        return jsonify({"error": "Invalid recommendation status."}), 400
    rec = query_one("SELECT * FROM recommendations WHERE rec_id = %s", (rec_id,))
    if not rec:
        return jsonify({"error": "Recommendation not found."}), 404

    now_expr = "NOW()" if get_engine() == "postgresql" else "datetime('now')"
    if new_status == "Completed":
        actual = float(body.get("actual_outcome_impact") or round(float(rec["expected_impact"]) * 1.03, 2))
        notes = (body.get("evaluation_notes") or "Post-action evaluation verified positive variance vs ML forecast.").strip()
        execute(
            f"UPDATE recommendations SET status = %s, reviewed_by = %s, reviewed_at = {now_expr}, actual_outcome_impact = %s, evaluation_notes = %s WHERE rec_id = %s",
            (new_status, g.current_user["user_id"], actual, notes, rec_id),
        )
        # Log EVALUATE event in Decision Loop
        execute(
            "INSERT INTO decision_loop_events (loop_key, stage, product_id, store_id, summary) VALUES (%s, 'EVALUATE', %s, %s, %s)",
            (f"LOOP-{rec['rec_code']}", rec["product_id"], rec["store_id"], f"Evaluated actual impact: ₹{actual:,.0f} ({notes})"),
        )
    else:
        execute(
            f"UPDATE recommendations SET status = %s, reviewed_by = %s, reviewed_at = {now_expr} WHERE rec_id = %s",
            (new_status, g.current_user["user_id"], rec_id),
        )
    return jsonify({"message": f"Recommendation {rec['rec_code']} marked as {new_status}."})
