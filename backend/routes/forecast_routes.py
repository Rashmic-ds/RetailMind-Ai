"""AI Demand Forecasting routes."""
from __future__ import annotations

import json
from flask import Blueprint, jsonify, request
from backend.auth import require_auth, require_roles
from backend.db import query_all, query_one

bp = Blueprint("forecasting", __name__, url_prefix="/api/forecasting")


def _parse_json(val):
    if isinstance(val, str):
        try:
            return json.loads(val)
        except Exception:
            return {}
    return val or {}


@bp.get("/overview")
@require_auth
def overview():
    store_id = request.args.get("store_id", type=int)
    category_id = request.args.get("category_id", type=int)
    horizon = request.args.get("horizon", "daily")
    if horizon not in ("daily", "weekly"):
        horizon = "daily"

    model_row = query_one("SELECT * FROM model_registry WHERE model_key = 'demand_forecaster'")
    model_info = None
    if model_row:
        model_info = {
            "model_name": model_row["model_name"],
            "algorithm": model_row["algorithm"],
            "version": model_row["version"],
            "metrics": _parse_json(model_row["metrics_json"]),
            "feature_importance": _parse_json(model_row["feature_importance"]),
            "training_rows": model_row["training_rows"],
            "trained_at": model_row["trained_at"],
        }

    clauses = ["horizon_type = %s"]
    params: list = [horizon]
    if horizon == "daily":
        if store_id:
            clauses.append("store_id = %s")
            params.append(store_id)
        if category_id:
            clauses.append("category_id = %s")
            params.append(category_id)
    where = "WHERE " + " AND ".join(clauses)

    series = query_all(
        f"""SELECT forecast_date,
                   ROUND(SUM(actual_qty), 2) AS actual_qty,
                   ROUND(SUM(predicted_qty), 2) AS predicted_qty,
                   ROUND(SUM(lower_bound), 2) AS lower_bound,
                   ROUND(SUM(upper_bound), 2) AS upper_bound,
                   ROUND(SUM(predicted_revenue), 2) AS predicted_revenue
            FROM demand_forecasts {where}
            GROUP BY forecast_date ORDER BY forecast_date ASC""",
        tuple(params),
    )

    prod_forecasts = query_all(
        """SELECT p.product_id, p.product_name, c.category_name,
                  COUNT(*) AS weeks, ROUND(SUM(df.predicted_qty),1) AS total_pred_qty,
                  ROUND(SUM(df.predicted_revenue),2) AS total_pred_rev,
                  MAX(df.explanation) AS explanation
           FROM demand_forecasts df
           JOIN products p ON p.product_id = df.product_id
           JOIN categories c ON c.category_id = p.category_id
           WHERE df.horizon_type = 'weekly' AND df.product_id IS NOT NULL
           GROUP BY p.product_id, p.product_name, c.category_name
           ORDER BY total_pred_rev DESC LIMIT 18"""
    )

    stores = query_all("SELECT store_id, store_name FROM stores ORDER BY store_id")
    categories = query_all("SELECT category_id, category_name FROM categories ORDER BY category_id")
    recent_explanations = query_all(
        """SELECT forecast_date, ROUND(predicted_qty,1) AS predicted_qty, model_name, explanation
           FROM demand_forecasts WHERE actual_qty IS NULL ORDER BY forecast_date ASC LIMIT 8"""
    )

    return jsonify({
        "model": model_info,
        "horizon": horizon,
        "series": series,
        "product_forecasts": prod_forecasts,
        "stores": stores,
        "categories": categories,
        "explanations": recent_explanations,
    })


@bp.post("/retrain")
@require_roles("admin", "manager")
def retrain():
    try:
        from backend.ml.forecasting import run_demand_forecasting
        metrics = run_demand_forecasting()
        return jsonify({"message": "Demand forecasting models retrained successfully.", "metrics": metrics})
    except ImportError:
        return jsonify({
            "error": "Live model retraining requires local ML dependencies (requirements-ml.txt). Serving pre-trained XGBoost & Random Forest forecasts."
        }), 400
