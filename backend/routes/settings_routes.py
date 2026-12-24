"""System settings, diagnostics, ML model registry, and database metadata routes."""
from __future__ import annotations

import json
from flask import Blueprint, jsonify
from backend.auth import require_auth
from backend.config import Config
from backend.db import get_db_info, query_all, query_one

bp = Blueprint("settings", __name__, url_prefix="/api/settings")


@bp.get("/status")
@require_auth
def status():
    db_info = get_db_info()
    counts = {}
    for tbl in ["stores", "categories", "suppliers", "products", "customers", "sales", "sale_items", "returns", "inventory", "demand_forecasts", "customer_segments", "risk_alerts", "recommendations", "product_associations"]:
        r = query_one(f"SELECT COUNT(*) AS n FROM {tbl}")
        counts[tbl] = int(r["n"]) if r else 0

    models = query_all("SELECT model_key, model_name, task_type, algorithm, version, metrics_json, training_rows, status, trained_at FROM model_registry ORDER BY model_key")
    for m in models:
        if isinstance(m.get("metrics_json"), str):
            try:
                m["metrics_json"] = json.loads(m["metrics_json"])
            except Exception:
                m["metrics_json"] = {}

    audits = query_all("SELECT table_name, action, record_id, details, created_at FROM audit_logs ORDER BY log_id DESC LIMIT 15")
    users = query_all("SELECT user_id, full_name, email, role, department, last_login_at FROM users ORDER BY user_id ASC")

    return jsonify({
        "database": db_info,
        "gemini": {
            "configured": Config.gemini_configured(),
            "model": Config.GEMINI_MODEL,
            "mode": "Live Google Gemini API" if Config.gemini_configured() else "Local Semantic Fallback (Add GEMINI_API_KEY in .env)",
        },
        "table_counts": counts,
        "models": models,
        "audit_logs": audits,
        "users": users,
    })
