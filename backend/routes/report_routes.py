"""Downloadable PDF Reports routes."""
from __future__ import annotations

import io
from flask import Blueprint, jsonify, send_file
from backend.auth import require_auth
from backend.reports import generate_report_pdf

bp = Blueprint("reports", __name__, url_prefix="/api/reports")

REPORT_CATALOG = [
    {"id": "sales", "title": "Sales & Revenue Intelligence", "description": "Store-by-store revenue, gross profit, order volume, AOV, and profit margin leaderboard.", "color": "indigo", "icon": "trending-up"},
    {"id": "inventory", "title": "Inventory Health & Replenishment", "description": "Critical and low-stock SKUs with remaining days of supply and AI-calculated reorder quantities.", "color": "emerald", "icon": "package-check"},
    {"id": "customers", "title": "Customer Intelligence & Churn", "description": "Top customers ranked by spend with K-Means segment, Random Forest churn risk, and 12-month CLV.", "color": "purple", "icon": "users"},
    {"id": "forecasts", "title": "AI Demand Forecast Report", "description": "28-day forward demand projections, confidence intervals, and holdout MAE/RMSE/R² metrics.", "color": "cyan", "icon": "brain-circuit"},
    {"id": "risks", "title": "Retail Risk Radar & Anomalies", "description": "Isolation Forest anomalies, return spikes, stock shortages, and churn exposure alerts.", "color": "coral", "icon": "shield-alert"},
]


@bp.get("/catalog")
@require_auth
def catalog():
    return jsonify({"reports": REPORT_CATALOG})


@bp.get("/download/<report_type>")
@require_auth
def download(report_type: str):
    if report_type not in {"sales", "inventory", "customers", "forecasts", "risks"}:
        return jsonify({"error": "Unknown report type."}), 404
    filename, pdf_bytes = generate_report_pdf(report_type)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )
