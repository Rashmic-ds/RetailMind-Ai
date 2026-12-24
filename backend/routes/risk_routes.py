"""Retail Risk Radar routes."""
from __future__ import annotations

import json
from flask import Blueprint, jsonify, request
from backend.auth import require_auth, require_roles
from backend.db import execute, get_engine, query_all, query_one

bp = Blueprint("risk", __name__, url_prefix="/api/risk")


@bp.get("/overview")
@require_auth
def overview():
    sev = request.args.get("severity")
    rtype = request.args.get("risk_type")
    status = request.args.get("status")

    clauses = []
    params: list = []
    if sev:
        clauses.append("a.severity = %s")
        params.append(sev)
    if rtype:
        clauses.append("a.risk_type = %s")
        params.append(rtype)
    if status:
        clauses.append("a.status = %s")
        params.append(status)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    alerts = query_all(
        f"""SELECT a.alert_id, a.alert_code, a.risk_type, a.severity, a.risk_score,
                   a.title, a.detection_method, a.explanation, a.suggested_action,
                   a.metric_value, a.baseline_value, a.status, a.detected_at,
                   p.product_name, st.store_name
            FROM risk_alerts a
            LEFT JOIN products p ON p.product_id = a.product_id
            LEFT JOIN stores st ON st.store_id = a.store_id
            {where}
            ORDER BY a.risk_score DESC, a.alert_id DESC LIMIT 60""",
        tuple(params),
    )

    by_sev = query_all("SELECT severity, COUNT(*) AS cnt FROM risk_alerts GROUP BY severity")
    by_type = query_all("SELECT risk_type, COUNT(*) AS cnt, ROUND(AVG(risk_score),1) AS avg_score FROM risk_alerts GROUP BY risk_type ORDER BY cnt DESC")
    reg = query_one("SELECT metrics_json FROM model_registry WHERE model_key='risk_isolation_forest'")
    meta = json.loads(reg["metrics_json"]) if reg and isinstance(reg["metrics_json"], str) else (reg["metrics_json"] if reg else {})

    sev_map = {r["severity"]: int(r["cnt"]) for r in by_sev}
    open_cnt = query_one("SELECT COUNT(*) AS n FROM risk_alerts WHERE status IN ('Open','Acknowledged')")
    avg_s = query_one("SELECT ROUND(AVG(risk_score),1) AS s FROM risk_alerts WHERE status != 'Resolved'")

    return jsonify({
        "summary": {
            "total": sum(sev_map.values()),
            "open": int(open_cnt["n"]),
            "critical": sev_map.get("Critical", 0),
            "high": sev_map.get("High", 0),
            "medium": sev_map.get("Medium", 0),
            "avg_risk_score": float(avg_s["s"] or 0),
            "isolation_forest_anomalies": meta.get("isolation_forest_anomalies", 0),
        },
        "by_severity": by_sev,
        "by_type": by_type,
        "alerts": alerts,
    })


@bp.post("/alerts/<int:alert_id>/status")
@require_roles("admin", "manager", "analyst")
def update_status(alert_id: int):
    body = request.get_json(silent=True) or {}
    new_status = body.get("status")
    if new_status not in ("Open", "Acknowledged", "In Progress", "Resolved", "Dismissed"):
        return jsonify({"error": "Invalid alert status."}), 400
    now_expr = "NOW()" if get_engine() == "postgresql" else "datetime('now')"
    if new_status == "Resolved":
        execute(f"UPDATE risk_alerts SET status = %s, resolved_at = {now_expr} WHERE alert_id = %s", (new_status, alert_id))
    else:
        execute("UPDATE risk_alerts SET status = %s WHERE alert_id = %s", (new_status, alert_id))
    return jsonify({"message": f"Alert marked as {new_status}."})
