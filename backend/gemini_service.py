"""
RetailMind AI — Natural-Language to SQL Service.

Primary mode: Google Gemini REST API (when GEMINI_API_KEY is configured).
Fallback mode: Clearly labelled Local Semantic NL-to-SQL engine — NEVER pretends
Gemini is active when it is not configured or unreachable.

Every generated SQL query (from Gemini OR fallback) passes through
backend.sql_guard.sanitize_and_validate_sql() before read-only execution.
"""
from __future__ import annotations

import json
import re
import requests

from backend.config import Config
from backend.db import get_engine, run_readonly_ai_query
from backend.sql_guard import SQLValidationError, sanitize_and_validate_sql

SCHEMA_PROMPT = """
You are RetailMind AI SQL Architect. Generate a SINGLE read-only SELECT query ONLY (no explanations, no markdown fences, no trailing text).
Dialect: {dialect}
Allowed tables & columns:
- stores(store_id, store_code, store_name, city, state, region, store_type, monthly_target)
- categories(category_id, category_name, department, target_margin)
- suppliers(supplier_id, supplier_name, city, lead_time_days, reliability_score)
- products(product_id, sku, product_name, brand, category_id, supplier_id, cost_price, unit_price, mrp, seasonality, elasticity)
- customers(customer_id, customer_code, full_name, gender, age_group, city, region, preferred_store_id, loyalty_tier, signup_date)
- sales(sale_id, invoice_number, store_id, customer_id, sale_date, payment_method, channel, total_amount, total_cost, gross_profit, discount_amount, is_promo, status)
- sale_items(sale_item_id, sale_id, product_id, quantity, unit_price, discount_pct, line_total, line_profit)
- returns(return_id, sale_id, product_id, store_id, return_date, quantity, refund_amount, reason)
- inventory(inventory_id, store_id, product_id, stock_qty, safety_stock, reorder_point, max_capacity, avg_daily_sales, days_of_supply, stock_status)
- demand_forecasts(forecast_id, product_id, category_id, store_id, forecast_date, horizon_type, actual_qty, predicted_qty, predicted_revenue, model_name)
- customer_segments(customer_id, recency_days, frequency, monetary_value, rfm_segment, cluster_label, churn_prob, churn_risk, clv_estimate)
- risk_alerts(alert_code, risk_type, severity, risk_score, title, product_id, store_id, status, explanation)
- recommendations(rec_code, rec_type, priority, title, expected_impact, status)
- product_associations(antecedent_id, consequent_id, support, confidence, lift, co_occurrence, est_bundle_lift_rev)
- Views: vw_monthly_revenue, vw_store_performance, vw_category_performance, vw_inventory_health

Rules:
1. Exclude cancelled sales with status != 'Cancelled'.
2. Always include sensible LIMIT (max 50).
3. Never query users or audit_logs.
4. Return ONLY valid SQL.
"""


def _extract_limit(q: str, default: int = 10) -> int:
    m = re.search(r"\b(?:top|limit|first|best)\s+(\d+)\b", q)
    if m:
        return max(1, min(50, int(m.group(1))))
    return default


def _local_semantic_sql(question: str) -> tuple[str, str, str]:
    """Transparent deterministic NL-to-SQL mapper for common retail BI queries."""
    q = question.lower().strip()
    lim = _extract_limit(q, 10)
    eng = get_engine()
    mexpr = "TO_CHAR(s.sale_date, 'YYYY-MM')" if eng == "postgresql" else "substr(s.sale_date, 1, 7)"

    if any(k in q for k in ["out of stock", "stockout", "low stock", "critical stock", "shortage", "replenish"]):
        return (
            f"SELECT p.product_name, st.store_name, i.stock_qty, i.reorder_point, i.avg_daily_sales, i.days_of_supply, i.stock_status "
            f"FROM inventory i JOIN products p ON p.product_id = i.product_id JOIN stores st ON st.store_id = i.store_id "
            f"WHERE i.stock_status IN ('Critical', 'Low') ORDER BY i.days_of_supply ASC, i.avg_daily_sales DESC LIMIT {max(lim, 15)}",
            "table",
            "Identifies SKUs at highest near-term stockout risk ordered by remaining days of supply.",
        )

    if any(k in q for k in ["overstock", "excess stock", "tied capital"]):
        return (
            f"SELECT p.product_name, st.store_name, i.stock_qty, i.max_capacity, i.days_of_supply, ROUND(i.stock_qty * p.cost_price, 2) AS stock_value "
            f"FROM inventory i JOIN products p ON p.product_id = i.product_id JOIN stores st ON st.store_id = i.store_id "
            f"WHERE i.stock_status = 'Overstock' ORDER BY stock_value DESC LIMIT {lim}",
            "bar",
            "Lists overstocked store-SKU items tying up the most working capital.",
        )

    if any(k in q for k in ["monthly", "month by month", "trend"]) and "category" in q:
        return (
            f"SELECT {mexpr} AS month, c.category_name, ROUND(SUM(si.line_total), 2) AS revenue "
            f"FROM sales s JOIN sale_items si ON si.sale_id = s.sale_id "
            f"JOIN products p ON p.product_id = si.product_id JOIN categories c ON c.category_id = p.category_id "
            f"WHERE s.status != 'Cancelled' GROUP BY {mexpr}, c.category_name ORDER BY month DESC, revenue DESC LIMIT 60",
            "bar",
            "Breaks down monthly net revenue across product categories.",
        )

    if any(k in q for k in ["monthly", "revenue trend", "growth", "over time"]):
        return (
            "SELECT month_key, revenue, gross_profit, orders, mom_growth_pct FROM vw_monthly_revenue ORDER BY month_key ASC LIMIT 24",
            "line",
            "Shows monthly revenue, gross profit, order volume, and month-over-month growth.",
        )

    if any(k in q for k in ["store", "branch", "location", "region"]):
        return (
            f"SELECT store_name, city, region, store_type, revenue, gross_profit, margin_pct, orders "
            f"FROM vw_store_performance ORDER BY revenue DESC LIMIT {max(lim, 12)}",
            "bar",
            "Ranks retail stores by total net revenue, gross profit, and margin percentage.",
        )

    if any(k in q for k in ["category", "categories", "department"]):
        return (
            "SELECT category_name, department, units_sold, revenue, gross_profit, margin_pct "
            "FROM vw_category_performance ORDER BY revenue DESC LIMIT 12",
            "doughnut",
            "Compares revenue, units sold, and gross margin across all categories.",
        )

    if any(k in q for k in ["not purchased", "inactive", "dormant", "haven't bought", "churn", "at risk customer", "at-risk customer"]):
        return (
            f"SELECT c.full_name, c.city, c.loyalty_tier, cs.recency_days, cs.frequency, ROUND(cs.monetary_value, 2) AS total_spend, "
            f"ROUND(cs.churn_prob * 100, 1) AS churn_risk_pct, cs.churn_risk, ROUND(cs.clv_estimate, 2) AS clv "
            f"FROM customer_segments cs JOIN customers c ON c.customer_id = cs.customer_id "
            f"WHERE cs.churn_risk IN ('Critical', 'High') ORDER BY cs.recency_days DESC, cs.monetary_value DESC LIMIT {max(lim, 15)}",
            "table",
            "Lists customers who have not purchased recently and carry elevated ML churn probability.",
        )

    if any(k in q for k in ["vip", "high value", "best customer", "top customer", "loyal"]):
        return (
            f"SELECT c.full_name, c.city, c.loyalty_tier, cs.frequency, ROUND(cs.monetary_value, 2) AS total_spend, "
            f"ROUND(cs.clv_estimate, 2) AS estimated_clv, cs.cluster_label "
            f"FROM customer_segments cs JOIN customers c ON c.customer_id = cs.customer_id "
            f"ORDER BY cs.monetary_value DESC LIMIT {lim}",
            "bar",
            "Displays highest-value customers ranked by lifetime spend and estimated CLV.",
        )

    if any(k in q for k in ["segment", "cluster", "rfm"]):
        return (
            "SELECT cluster_label, COUNT(*) AS customers, ROUND(AVG(monetary_value), 2) AS avg_spend, "
            "ROUND(AVG(recency_days), 1) AS avg_recency_days, ROUND(AVG(churn_prob)*100, 1) AS avg_churn_pct "
            "FROM customer_segments GROUP BY cluster_label ORDER BY avg_spend DESC",
            "bar",
            "Summarizes K-Means customer segments with spend, recency, and churn risk.",
        )

    if any(k in q for k in ["return", "refund", "defect"]):
        return (
            f"SELECT p.product_name, c.category_name, COUNT(r.return_id) AS return_count, "
            f"ROUND(SUM(r.refund_amount), 2) AS refund_total "
            f"FROM returns r JOIN products p ON p.product_id = r.product_id JOIN categories c ON c.category_id = p.category_id "
            f"GROUP BY p.product_id, p.product_name, c.category_name ORDER BY return_count DESC LIMIT {lim}",
            "bar",
            "Highlights products generating the highest return count and refund amount.",
        )

    if any(k in q for k in ["bundle", "together", "basket", "association", "cross-sell", "cross sell"]):
        return (
            f"SELECT p1.product_name AS item_a, p2.product_name AS item_b, ROUND(pa.confidence * 100, 1) AS confidence_pct, "
            f"ROUND(pa.lift, 2) AS lift, pa.co_occurrence, ROUND(pa.est_bundle_lift_rev, 2) AS est_lift_rev "
            f"FROM product_associations pa JOIN products p1 ON p1.product_id = pa.antecedent_id "
            f"JOIN products p2 ON p2.product_id = pa.consequent_id ORDER BY pa.lift DESC LIMIT {lim}",
            "bar",
            "Shows strongest co-purchased product pairs discovered by Market Basket mining.",
        )

    if any(k in q for k in ["risk", "alert", "anomaly", "radar"]):
        return (
            f"SELECT alert_code, risk_type, severity, risk_score, title, status "
            f"FROM risk_alerts ORDER BY risk_score DESC LIMIT {max(lim, 12)}",
            "table",
            "Surfaces highest-severity Retail Risk Radar alerts across stores and products.",
        )

    if any(k in q for k in ["forecast", "predict", "demand next"]):
        return (
            "SELECT forecast_date, ROUND(SUM(predicted_qty), 1) AS predicted_units, ROUND(SUM(predicted_revenue), 2) AS predicted_revenue "
            "FROM demand_forecasts WHERE actual_qty IS NULL AND horizon_type = 'daily' "
            "GROUP BY forecast_date ORDER BY forecast_date ASC LIMIT 28",
            "line",
            "Displays upcoming 28-day ML demand forecast across all stores and categories.",
        )

    if any(k in q for k in ["payment", "upi", "card", "cash"]):
        return (
            "SELECT payment_method, COUNT(*) AS orders, ROUND(SUM(total_amount), 2) AS revenue "
            "FROM sales WHERE status != 'Cancelled' GROUP BY payment_method ORDER BY revenue DESC",
            "doughnut",
            "Shows sales and order distribution across payment methods.",
        )

    if any(k in q for k in ["channel", "online", "mobile", "in-store"]):
        return (
            "SELECT channel, COUNT(*) AS orders, ROUND(SUM(total_amount), 2) AS revenue, ROUND(AVG(total_amount), 2) AS avg_order_value "
            "FROM sales WHERE status != 'Cancelled' GROUP BY channel ORDER BY revenue DESC",
            "bar",
            "Compares order volume, revenue, and AOV by sales channel.",
        )

    if any(k in q for k in ["recommend", "action", "suggestion"]):
        return (
            "SELECT rec_code, rec_type, priority, title, impact_label, status "
            "FROM recommendations ORDER BY expected_impact DESC LIMIT 12",
            "table",
            "Lists top AI recommendations ranked by estimated financial impact.",
        )

    # Default: highest revenue products
    return (
        f"SELECT p.product_name, c.category_name, SUM(si.quantity) AS units_sold, "
        f"ROUND(SUM(si.line_total), 2) AS revenue, ROUND(SUM(si.line_profit), 2) AS gross_profit "
        f"FROM sale_items si JOIN products p ON p.product_id = si.product_id "
        f"JOIN categories c ON c.category_id = p.category_id "
        f"GROUP BY p.product_id, p.product_name, c.category_name ORDER BY revenue DESC LIMIT {lim}",
        "bar",
        "Returns the highest-revenue products with units sold and gross profit.",
    )


def _call_gemini_for_sql(question: str) -> str:
    dialect = "PostgreSQL" if get_engine() == "postgresql" else "SQLite"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{Config.GEMINI_MODEL}:generateContent"
    payload = {
        "contents": [{
            "parts": [
                {"text": SCHEMA_PROMPT.format(dialect=dialect)},
                {"text": f"User question: {question}"},
            ]
        }],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 450},
    }
    resp = requests.post(
        url,
        params={"key": Config.GEMINI_API_KEY},
        json=payload,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    return text


def _infer_chart_type(cols: list[str], rows: list[dict], hint: str = "bar") -> str:
    if not rows or len(cols) < 2:
        return "table"
    if hint in ("line", "bar", "doughnut", "table"):
        return hint
    first_col = cols[0].lower()
    if any(k in first_col for k in ("date", "month", "week")):
        return "line"
    return "bar"


def _build_answer_summary(question: str, cols: list[str], rows: list[dict], base_expl: str) -> str:
    if not rows:
        return f"Query executed successfully against the live database, returning 0 matching records. {base_expl}"
    top = rows[0]
    first_key = cols[0]
    num_cols = [c for c in cols[1:] if isinstance(top.get(c), (int, float))]
    if num_cols:
        mk = num_cols[0]
        mv = top[mk]
        formatted = f"{mv:,.2f}" if isinstance(mv, float) else f"{mv:,}"
        return f"{base_expl} Returned {len(rows)} row(s). Top entry is **{top[first_key]}** with `{mk}` = **{formatted}**."
    return f"{base_expl} Returned {len(rows)} row(s) directly from the database."


def answer_question(question: str) -> dict:
    question = (question or "").strip()
    if not question:
        raise ValueError("Please enter a question.")

    engine_mode = "local-semantic"
    gemini_notice = None
    hint = "bar"
    base_expl = ""

    if Config.gemini_configured():
        try:
            raw_sql = _call_gemini_for_sql(question)
            engine_mode = f"gemini:{Config.GEMINI_MODEL}"
            base_expl = f"Generated live by Google Gemini ({Config.GEMINI_MODEL}) and executed read-only."
        except Exception as exc:
            gemini_notice = f"Gemini API call failed ({exc.__class__.__name__}). Switched to clearly labelled local semantic SQL engine."
            raw_sql, hint, base_expl = _local_semantic_sql(question)
            engine_mode = "local-semantic-fallback"
    else:
        gemini_notice = (
            "GEMINI_API_KEY is not configured in .env. Using the local semantic NL-to-SQL engine "
            "against live database records. Add GEMINI_API_KEY to enable live Gemini SQL generation."
        )
        raw_sql, hint, base_expl = _local_semantic_sql(question)

    validated_sql = sanitize_and_validate_sql(raw_sql)
    cols, rows, elapsed_ms = run_readonly_ai_query(validated_sql)
    chart_type = _infer_chart_type(cols, rows, hint)
    explanation = _build_answer_summary(question, cols, rows, base_expl)

    return {
        "question": question,
        "sql": validated_sql,
        "engine_mode": engine_mode,
        "gemini_active": engine_mode.startswith("gemini:"),
        "notice": gemini_notice,
        "columns": cols,
        "rows": rows,
        "row_count": len(rows),
        "execution_ms": elapsed_ms,
        "chart_type": chart_type,
        "explanation": explanation,
    }
