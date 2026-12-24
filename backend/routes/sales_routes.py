"""Sales Intelligence routes."""
from __future__ import annotations

from flask import Blueprint, jsonify, request
from backend.auth import require_auth
from backend.db import get_engine, month_expr, query_all, query_one

bp = Blueprint("sales", __name__, url_prefix="/api/sales")


@bp.get("/summary")
@require_auth
def summary():
    region = request.args.get("region")
    channel = request.args.get("channel")
    clauses = ["s.status != 'Cancelled'"]
    params: list = []
    if region:
        clauses.append("st.region = %s")
        params.append(region)
    if channel:
        clauses.append("s.channel = %s")
        params.append(channel)
    where = "WHERE " + " AND ".join(clauses)
    mexp = month_expr("s.sale_date")

    kpis = query_one(
        f"""SELECT ROUND(COALESCE(SUM(s.total_amount),0),2) AS revenue,
                   ROUND(COALESCE(SUM(s.gross_profit),0),2) AS profit,
                   ROUND(COALESCE(SUM(s.discount_amount),0),2) AS discounts,
                   COUNT(*) AS orders,
                   ROUND(COALESCE(AVG(s.total_amount),0),2) AS aov
            FROM sales s JOIN stores st ON st.store_id = s.store_id {where}""",
        tuple(params),
    )
    monthly = query_all(
        f"""SELECT {mexp} AS month_key, ROUND(SUM(s.total_amount),2) AS revenue,
                   ROUND(SUM(s.gross_profit),2) AS profit, COUNT(*) AS orders
            FROM sales s JOIN stores st ON st.store_id = s.store_id {where}
            GROUP BY {mexp} ORDER BY month_key ASC""",
        tuple(params),
    )
    channels = query_all(
        f"""SELECT s.channel, COUNT(*) AS orders, ROUND(SUM(s.total_amount),2) AS revenue,
                   ROUND(AVG(s.total_amount),2) AS aov
            FROM sales s JOIN stores st ON st.store_id = s.store_id {where}
            GROUP BY s.channel ORDER BY revenue DESC""",
        tuple(params),
    )
    payments = query_all(
        f"""SELECT s.payment_method, COUNT(*) AS orders, ROUND(SUM(s.total_amount),2) AS revenue
            FROM sales s JOIN stores st ON st.store_id = s.store_id {where}
            GROUP BY s.payment_method ORDER BY revenue DESC""",
        tuple(params),
    )
    stores = query_all(
        f"""SELECT st.store_id, st.store_name, st.city, st.region, st.store_type,
                   COUNT(*) AS orders, ROUND(SUM(s.total_amount),2) AS revenue,
                   ROUND(SUM(s.gross_profit),2) AS profit,
                   ROUND(SUM(s.gross_profit)/NULLIF(SUM(s.total_amount),0)*100,2) AS margin_pct
            FROM sales s JOIN stores st ON st.store_id = s.store_id {where}
            GROUP BY st.store_id, st.store_name, st.city, st.region, st.store_type
            ORDER BY revenue DESC""",
        tuple(params),
    )
    recent_orders = query_all(
        f"""SELECT s.invoice_number, s.sale_date, st.store_name, c.full_name AS customer_name,
                   s.channel, s.payment_method, ROUND(s.total_amount,2) AS total_amount,
                   ROUND(s.gross_profit,2) AS gross_profit, s.status
            FROM sales s JOIN stores st ON st.store_id = s.store_id
            JOIN customers c ON c.customer_id = s.customer_id
            {where} ORDER BY s.sale_id DESC LIMIT 20""",
        tuple(params),
    )
    promo_cond = "s.is_promo = TRUE" if get_engine() == "postgresql" else "s.is_promo = 1"
    promo_vs_reg = query_all(
        f"""SELECT CASE WHEN {promo_cond} THEN 'Promotional' ELSE 'Regular' END AS segment,
                   COUNT(*) AS orders, ROUND(AVG(s.total_amount),2) AS aov,
                   ROUND(SUM(s.total_amount),2) AS revenue,
                   ROUND(SUM(s.gross_profit)/NULLIF(SUM(s.total_amount),0)*100,2) AS margin_pct
            FROM sales s JOIN stores st ON st.store_id = s.store_id {where}
            GROUP BY s.is_promo""",
        tuple(params),
    )
    return jsonify({
        "kpis": kpis, "monthly": monthly, "channels": channels,
        "payments": payments, "stores": stores, "recent_orders": recent_orders,
        "promo_comparison": promo_vs_reg,
    })
