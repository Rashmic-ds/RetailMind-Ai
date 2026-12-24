"""Customer Intelligence routes: RFM, K-Means segments, Churn, CLV, History."""
from __future__ import annotations

import json
from flask import Blueprint, jsonify, request
from backend.auth import require_auth
from backend.db import query_all, query_one

bp = Blueprint("customers", __name__, url_prefix="/api/customers")


@bp.get("/overview")
@require_auth
def overview():
    segment = request.args.get("segment")
    risk = request.args.get("churn_risk")
    search = (request.args.get("q") or "").strip()

    kpis = query_one(
        """SELECT COUNT(*) AS total,
                  ROUND(AVG(monetary_value),2) AS avg_spend,
                  ROUND(SUM(clv_estimate),2) AS total_clv,
                  ROUND(AVG(churn_prob)*100,1) AS avg_churn_pct,
                  SUM(CASE WHEN churn_risk IN ('Critical','High') THEN 1 ELSE 0 END) AS high_risk_count,
                  SUM(CASE WHEN recency_days > 90 THEN 1 ELSE 0 END) AS inactive_count,
                  SUM(CASE WHEN cluster_label = 'VIP Power Buyers' THEN 1 ELSE 0 END) AS vip_count
           FROM customer_segments"""
    )
    clusters = query_all(
        """SELECT cluster_id, cluster_label, COUNT(*) AS count,
                  ROUND(AVG(recency_days),1) AS avg_recency,
                  ROUND(AVG(frequency),2) AS avg_frequency,
                  ROUND(AVG(monetary_value),2) AS avg_spend,
                  ROUND(AVG(clv_estimate),2) AS avg_clv,
                  ROUND(AVG(churn_prob)*100,1) AS avg_churn_pct
           FROM customer_segments GROUP BY cluster_id, cluster_label ORDER BY avg_spend DESC"""
    )
    rfm_dist = query_all(
        "SELECT rfm_segment, COUNT(*) AS count, ROUND(SUM(monetary_value),2) AS revenue FROM customer_segments GROUP BY rfm_segment ORDER BY count DESC"
    )
    churn_dist = query_all(
        "SELECT churn_risk, COUNT(*) AS count, ROUND(SUM(clv_estimate),2) AS clv_at_risk FROM customer_segments GROUP BY churn_risk"
    )

    clauses = []
    params: list = []
    if segment:
        clauses.append("cs.cluster_label = %s")
        params.append(segment)
    if risk:
        clauses.append("cs.churn_risk = %s")
        params.append(risk)
    if search:
        clauses.append("(c.full_name ILIKE %s OR c.customer_code ILIKE %s OR c.city ILIKE %s)")
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    customers = query_all(
        f"""SELECT c.customer_id, c.customer_code, c.full_name, c.email, c.city, c.region, c.loyalty_tier,
                   cs.recency_days, cs.frequency, ROUND(cs.monetary_value,2) AS monetary_value,
                   cs.r_score, cs.f_score, cs.m_score, cs.rfm_segment, cs.cluster_label,
                   ROUND(cs.churn_prob*100,1) AS churn_pct, cs.churn_risk,
                   ROUND(cs.clv_estimate,2) AS clv_estimate, cs.ai_explanation
            FROM customer_segments cs JOIN customers c ON c.customer_id = cs.customer_id
            {where}
            ORDER BY cs.monetary_value DESC LIMIT 50""",
        tuple(params),
    )

    models = query_all("SELECT model_key, algorithm, metrics_json, feature_importance FROM model_registry WHERE model_key IN ('customer_kmeans','churn_classifier')")
    ml_info = {}
    for m in models:
        ml_info[m["model_key"]] = {
            "algorithm": m["algorithm"],
            "metrics": json.loads(m["metrics_json"]) if isinstance(m["metrics_json"], str) else m["metrics_json"],
            "feature_importance": json.loads(m["feature_importance"]) if isinstance(m["feature_importance"], str) and m["feature_importance"] else (m["feature_importance"] or {}),
        }

    return jsonify({
        "kpis": kpis, "clusters": clusters, "rfm_distribution": rfm_dist,
        "churn_distribution": churn_dist, "customers": customers, "models": ml_info,
    })


@bp.get("/<int:customer_id>/history")
@require_auth
def history(customer_id: int):
    profile = query_one(
        """SELECT c.customer_id, c.customer_code, c.full_name, c.email, c.city, c.region, c.loyalty_tier, c.signup_date,
                  cs.recency_days, cs.frequency, cs.monetary_value, cs.rfm_segment, cs.cluster_label,
                  ROUND(cs.churn_prob*100,1) AS churn_pct, cs.churn_risk, cs.clv_estimate, cs.ai_explanation
           FROM customers c JOIN customer_segments cs ON cs.customer_id = c.customer_id
           WHERE c.customer_id = %s""",
        (customer_id,),
    )
    if not profile:
        return jsonify({"error": "Customer not found."}), 404
    orders = query_all(
        """SELECT s.invoice_number, s.sale_date, st.store_name, s.channel, s.payment_method,
                  ROUND(s.total_amount,2) AS total_amount, s.status
           FROM sales s JOIN stores st ON st.store_id = s.store_id
           WHERE s.customer_id = %s ORDER BY s.sale_date DESC LIMIT 20""",
        (customer_id,),
    )
    return jsonify({"profile": profile, "orders": orders})
