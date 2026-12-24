"""Smart Inventory Guardian routes with transactional PO replenishment."""
from __future__ import annotations

from datetime import date, timedelta
from flask import Blueprint, g, jsonify, request
from backend.auth import require_auth, require_roles
from backend.db import execute, get_connection, get_engine, query_all, query_one

bp = Blueprint("inventory", __name__, url_prefix="/api/inventory")


@bp.get("/overview")
@require_auth
def overview():
    status_filter = request.args.get("status")
    store_id = request.args.get("store_id", type=int)
    search = (request.args.get("q") or "").strip()

    counts = query_all("SELECT stock_status, COUNT(*) AS cnt, ROUND(SUM(stock_value),2) AS value FROM vw_inventory_health GROUP BY stock_status")
    cmap = {r["stock_status"]: int(r["cnt"]) for r in counts}
    tot = max(1, sum(cmap.values()))
    health_score = round((cmap.get("Healthy", 0) * 1.0 + cmap.get("Overstock", 0) * 0.72 + cmap.get("Low", 0) * 0.45 + cmap.get("Critical", 0) * 0.10) / tot * 100.0, 1)

    clauses = []
    params: list = []
    if status_filter and status_filter in ("Critical", "Low", "Healthy", "Overstock"):
        clauses.append("stock_status = %s")
        params.append(status_filter)
    if store_id:
        clauses.append("store_id = %s")
        params.append(store_id)
    if search:
        clauses.append("(product_name ILIKE %s OR sku ILIKE %s)")
        params.extend([f"%{search}%", f"%{search}%"])
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    items = query_all(
        f"""SELECT inventory_id, store_id, store_name, product_id, sku, product_name,
                   category_name, supplier_name, lead_time_days, stock_qty, safety_stock,
                   reorder_point, max_capacity, avg_daily_sales, days_of_supply,
                   stock_status, stock_value, recommended_reorder_qty
            FROM vw_inventory_health {where}
            ORDER BY CASE stock_status WHEN 'Critical' THEN 1 WHEN 'Low' THEN 2 WHEN 'Overstock' THEN 3 ELSE 4 END,
                     days_of_supply ASC
            LIMIT 60""",
        tuple(params),
    )

    purchase_orders = query_all(
        """SELECT po.po_id, po.po_number, st.store_name, sp.supplier_name,
                  po.order_date, po.expected_date, ROUND(po.total_amount,2) AS total_amount, po.status
           FROM purchase_orders po
           JOIN stores st ON st.store_id = po.store_id
           JOIN suppliers sp ON sp.supplier_id = po.supplier_id
           ORDER BY po.po_id DESC LIMIT 15"""
    )
    stores = query_all("SELECT store_id, store_name FROM stores ORDER BY store_id")
    by_category = query_all(
        """SELECT category_name, stock_status, COUNT(*) AS cnt
           FROM vw_inventory_health GROUP BY category_name, stock_status"""
    )

    return jsonify({
        "health_score": health_score,
        "summary": {
            "total": sum(cmap.values()),
            "critical": cmap.get("Critical", 0),
            "low": cmap.get("Low", 0),
            "healthy": cmap.get("Healthy", 0),
            "overstock": cmap.get("Overstock", 0),
            "total_value": round(sum(float(r["value"] or 0) for r in counts), 2),
        },
        "items": items,
        "purchase_orders": purchase_orders,
        "stores": stores,
        "by_category": by_category,
    })


@bp.post("/replenish")
@require_roles("admin", "manager")
def approve_replenishment():
    body = request.get_json(silent=True) or {}
    inventory_id = body.get("inventory_id")
    qty = int(body.get("quantity") or 0)
    if not inventory_id or qty <= 0:
        return jsonify({"error": "Valid inventory_id and positive quantity are required."}), 400

    inv = query_one(
        """SELECT i.inventory_id, i.store_id, i.product_id, i.stock_qty, i.reorder_point,
                  i.safety_stock, i.max_capacity, i.avg_daily_sales,
                  p.cost_price, p.supplier_id, p.product_name, sp.lead_time_days
           FROM inventory i JOIN products p ON p.product_id = i.product_id
           JOIN suppliers sp ON sp.supplier_id = p.supplier_id
           WHERE i.inventory_id = %s""",
        (int(inventory_id),),
    )
    if not inv:
        return jsonify({"error": "Inventory record not found."}), 404

    new_qty = int(inv["stock_qty"]) + qty
    if new_qty <= max(int(inv["safety_stock"]) // 2, 5):
        new_status = "Critical"
    elif new_qty <= int(inv["reorder_point"]):
        new_status = "Low"
    elif new_qty >= int(inv["max_capacity"]) * 0.90:
        new_status = "Overstock"
    else:
        new_status = "Healthy"
    new_dos = round(new_qty / max(0.05, float(inv["avg_daily_sales"])), 2)
    po_num = f"PO-AI-{date.today().strftime('%Y%m%d')}-{int(inventory_id)}"
    total_amt = round(qty * float(inv["cost_price"]), 2)
    exp_date = (date.today() + timedelta(days=int(inv["lead_time_days"]))).isoformat()

    eng = get_engine()
    with get_connection(readonly=False) as conn:
        if eng == "postgresql":
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO purchase_orders (po_number, store_id, supplier_id, order_date, expected_date, total_amount, status, approved_by, notes) "
                    "VALUES (%s,%s,%s,CURRENT_DATE,%s,%s,'Approved',%s,%s) ON CONFLICT (po_number) DO UPDATE SET total_amount = purchase_orders.total_amount + EXCLUDED.total_amount RETURNING po_id",
                    (po_num, inv["store_id"], inv["supplier_id"], exp_date, total_amt, g.current_user["user_id"], f"Manager approved restock for {inv['product_name']}"),
                )
                po_id = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO purchase_order_items (po_id, product_id, ordered_qty, unit_cost, line_total, received_qty) VALUES (%s,%s,%s,%s,%s,0)",
                    (po_id, inv["product_id"], qty, inv["cost_price"], total_amt),
                )
                cur.execute("UPDATE inventory SET stock_qty = %s, last_restocked_at = NOW() WHERE inventory_id = %s", (new_qty, inventory_id))
        else:
            conn.execute(
                "INSERT OR REPLACE INTO purchase_orders (po_number, store_id, supplier_id, order_date, expected_date, total_amount, status, approved_by, notes) "
                "VALUES (?,?,?,?,?,?,'Approved',?,?)",
                (po_num, inv["store_id"], inv["supplier_id"], date.today().isoformat(), exp_date, total_amt, g.current_user["user_id"], f"Manager approved restock for {inv['product_name']}"),
            )
            po_id = conn.execute("SELECT po_id FROM purchase_orders WHERE po_number = ?", (po_num,)).fetchone()[0]
            conn.execute(
                "INSERT INTO purchase_order_items (po_id, product_id, ordered_qty, unit_cost, line_total, received_qty) VALUES (?,?,?,?,?,0)",
                (po_id, inv["product_id"], qty, inv["cost_price"], total_amt),
            )
            conn.execute(
                "UPDATE inventory SET stock_qty = ?, days_of_supply = ?, stock_status = ?, last_restocked_at = datetime('now'), updated_at = datetime('now') WHERE inventory_id = ?",
                (new_qty, new_dos, new_status, inventory_id),
            )
            conn.execute(
                "INSERT INTO audit_logs (table_name, action, record_id, details, actor_user_id) VALUES ('inventory','REPLENISH',?,?,?)",
                (po_num, f"Added {qty} units to inventory_id={inventory_id}", g.current_user["user_id"]),
            )

    return jsonify({"message": f"Replenishment approved ({po_num}). Stock updated to {new_qty} units ({new_status}).", "po_number": po_num, "new_qty": new_qty, "new_status": new_status})
