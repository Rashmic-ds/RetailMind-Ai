"""Dashboard overview, global search, notifications, and Decision Loop APIs."""
from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.auth import require_auth
from backend.db import execute, get_engine, query_all, query_one

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@bp.get("/overview")
@require_auth
def overview():
    store_id = request.args.get("store_id", type=int)
    sales_where = "WHERE status != 'Cancelled'"
    params: list = []
    if store_id:
        sales_where += " AND store_id = %s"
        params.append(store_id)

    sales_kpi = query_one(
        f"""
        SELECT
            COALESCE(SUM(total_amount), 0) AS total_revenue,
            COALESCE(SUM(gross_profit), 0) AS gross_profit,
            COUNT(*) AS total_orders,
            COUNT(DISTINCT customer_id) AS active_customers,
            COALESCE(AVG(total_amount), 0) AS avg_order_value
        FROM sales {sales_where}
        """,
        tuple(params),
    )
    total_units = query_one(
        f"SELECT COALESCE(SUM(si.quantity), 0) AS units FROM sale_items si JOIN sales s ON s.sale_id = si.sale_id {sales_where.replace('status', 's.status').replace('store_id', 's.store_id')}",
        tuple(params),
    )
    total_customers = query_one("SELECT COUNT(*) AS n FROM customers")
    total_products = query_one("SELECT COUNT(*) AS n FROM products")
    inv_where = f"WHERE store_id = %s" if store_id else ""
    inv_params = (store_id,) if store_id else ()
    low_stock = query_one(
        f"SELECT COUNT(*) AS n FROM inventory {inv_where + (' AND ' if inv_where else 'WHERE ')} stock_status IN ('Critical','Low')",
        inv_params,
    )
    risk_count = query_one("SELECT COUNT(*) AS n FROM risk_alerts WHERE status IN ('Open','Acknowledged')")

    # Charts directly from SQL views & aggregations
    monthly = query_all("SELECT month_key, revenue, gross_profit, orders, mom_growth_pct FROM vw_monthly_revenue ORDER BY month_key ASC")
    categories = query_all("SELECT category_name, revenue, gross_profit, units_sold, margin_pct FROM vw_category_performance ORDER BY revenue DESC")
    top_products = query_all(
        """
        SELECT p.product_id, p.product_name, c.category_name, SUM(si.quantity) AS units,
               ROUND(SUM(si.line_total), 2) AS revenue, ROUND(SUM(si.line_profit), 2) AS profit
        FROM sale_items si JOIN products p ON p.product_id = si.product_id
        JOIN categories c ON c.category_id = p.category_id
        GROUP BY p.product_id, p.product_name, c.category_name
        ORDER BY revenue DESC LIMIT 8
        """
    )
    stores = query_all("SELECT store_id, store_name, city, region, revenue, gross_profit, margin_pct, orders FROM vw_store_performance ORDER BY revenue DESC")
    inv_dist = query_all(
        f"SELECT stock_status, COUNT(*) AS cnt FROM inventory {inv_where} GROUP BY stock_status",
        inv_params,
    )
    cust_seg = query_all(
        "SELECT cluster_label, COUNT(*) AS cnt, ROUND(AVG(monetary_value),2) AS avg_spend FROM customer_segments GROUP BY cluster_label ORDER BY avg_spend DESC"
    )
    actual_vs_pred = query_all(
        """
        SELECT forecast_date, ROUND(SUM(actual_qty),1) AS actual_qty, ROUND(SUM(predicted_qty),1) AS predicted_qty
        FROM demand_forecasts
        WHERE horizon_type = 'daily' AND actual_qty IS NOT NULL
        GROUP BY forecast_date ORDER BY forecast_date ASC LIMIT 35
        """
    )
    # Signature Decision Loop preview
    loop_sample = query_all(
        """
        SELECT loop_key, stage, summary, created_at
        FROM decision_loop_events
        WHERE loop_key = (SELECT loop_key FROM decision_loop_events WHERE stage='EVALUATE' LIMIT 1)
        ORDER BY event_id ASC
        """
    )
    if not loop_sample:
        loop_sample = query_all("SELECT loop_key, stage, summary, created_at FROM decision_loop_events ORDER BY event_id ASC LIMIT 5")

    return jsonify({
        "kpis": {
            "total_revenue": round(float(sales_kpi["total_revenue"]), 2),
            "total_sales": int(total_units["units"]),
            "total_customers": int(total_customers["n"]),
            "total_orders": int(sales_kpi["total_orders"]),
            "total_products": int(total_products["n"]),
            "gross_profit": round(float(sales_kpi["gross_profit"]), 2),
            "avg_order_value": round(float(sales_kpi["avg_order_value"]), 2),
            "low_stock_products": int(low_stock["n"]),
            "ai_risk_alerts": int(risk_count["n"]),
            "margin_pct": round(float(sales_kpi["gross_profit"]) / max(1.0, float(sales_kpi["total_revenue"])) * 100.0, 1),
        },
        "charts": {
            "monthly_revenue": monthly,
            "sales_by_category": categories,
            "top_products": top_products,
            "store_performance": stores,
            "inventory_distribution": inv_dist,
            "customer_segmentation": cust_seg,
            "actual_vs_predicted": actual_vs_pred,
        },
        "decision_loop": loop_sample,
        "stores_filter": [{"store_id": s["store_id"], "store_name": s["store_name"]} for s in stores],
    })


@bp.get("/search")
@require_auth
def global_search():
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify({"products": [], "customers": [], "stores": []})
    like = f"%{q}%"
    products = query_all(
        "SELECT product_id, sku, product_name, brand, unit_price FROM products WHERE product_name ILIKE %s OR sku ILIKE %s LIMIT 6",
        (like, like),
    )
    customers = query_all(
        "SELECT customer_id, customer_code, full_name, city, loyalty_tier FROM customers WHERE full_name ILIKE %s OR customer_code ILIKE %s LIMIT 6",
        (like, like),
    )
    stores = query_all(
        "SELECT store_id, store_code, store_name, city, region FROM stores WHERE store_name ILIKE %s OR city ILIKE %s LIMIT 5",
        (like, like),
    )
    return jsonify({"products": products, "customers": customers, "stores": stores})


@bp.get("/notifications")
@require_auth
def get_notifications():
    items = query_all("SELECT notif_id, title, message, category, severity, is_read, link_route, created_at FROM notifications ORDER BY notif_id DESC LIMIT 20")
    unread = sum(1 for i in items if not i["is_read"])
    return jsonify({"items": items, "unread_count": unread})


@bp.post("/notifications/read-all")
@require_auth
def mark_all_read():
    val = "TRUE" if get_engine() == "postgresql" else "1"
    execute(f"UPDATE notifications SET is_read = {val}")
    return jsonify({"ok": True})
