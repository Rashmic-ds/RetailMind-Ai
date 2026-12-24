"""Dynamic Pricing Intelligence routes with manager approval workflow."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from backend.auth import require_auth, require_roles
from backend.db import execute, get_engine, query_all, query_one

bp = Blueprint("pricing", __name__, url_prefix="/api/pricing")


@bp.get("/overview")
@require_auth
def overview():
    cat_margins = query_all(
        """SELECT c.category_id, c.category_name, c.target_margin,
                  ROUND(AVG(p.unit_price),2) AS avg_price,
                  ROUND(AVG((p.unit_price - p.cost_price)/p.unit_price*100),2) AS avg_margin_pct,
                  ROUND(AVG(p.elasticity),2) AS avg_elasticity,
                  ROUND(AVG(si.discount_pct),2) AS avg_discount_pct,
                  ROUND(SUM(si.line_total),2) AS revenue,
                  ROUND(SUM(si.line_profit),2) AS profit
           FROM categories c
           JOIN products p ON p.category_id = c.category_id
           LEFT JOIN sale_items si ON si.product_id = p.product_id
           GROUP BY c.category_id, c.category_name, c.target_margin
           ORDER BY revenue DESC"""
    )
    discount_buckets = query_all(
        """SELECT CASE WHEN discount_pct = 0 THEN 'No Discount (0%)'
                       WHEN discount_pct <= 5 THEN 'Light (1-5%)'
                       WHEN discount_pct <= 10 THEN 'Moderate (6-10%)'
                       WHEN discount_pct <= 15 THEN 'Strong (11-15%)'
                       ELSE 'Deep (20%+)' END AS bucket,
                  COUNT(*) AS line_items,
                  ROUND(SUM(line_total),2) AS revenue,
                  ROUND(SUM(line_profit),2) AS profit,
                  ROUND(SUM(line_profit)/NULLIF(SUM(line_total),0)*100,2) AS margin_pct
           FROM sale_items GROUP BY bucket ORDER BY revenue DESC"""
    )
    products = query_all(
        """SELECT p.product_id, p.sku, p.product_name, c.category_name,
                  p.cost_price, p.unit_price, p.mrp, p.elasticity,
                  ROUND((p.unit_price - p.cost_price)/p.unit_price*100,1) AS margin_pct,
                  COALESCE(SUM(si.quantity),0) AS units_sold,
                  ROUND(COALESCE(SUM(si.line_total),0),2) AS revenue,
                  ROUND(COALESCE(AVG(si.discount_pct),0),1) AS avg_disc_pct
           FROM products p JOIN categories c ON c.category_id = p.category_id
           LEFT JOIN sale_items si ON si.product_id = p.product_id
           GROUP BY p.product_id, p.sku, p.product_name, c.category_name, p.cost_price, p.unit_price, p.mrp, p.elasticity
           ORDER BY revenue DESC LIMIT 40"""
    )
    experiments = query_all(
        """SELECT pe.experiment_id, p.product_name, pe.current_price, pe.proposed_price,
                  pe.discount_pct, pe.est_demand_change_pct, pe.est_revenue_delta,
                  pe.est_profit_delta, pe.rationale, pe.status, pe.created_at
           FROM price_experiments pe JOIN products p ON p.product_id = pe.product_id
           ORDER BY pe.experiment_id DESC LIMIT 20"""
    )
    return jsonify({
        "category_margins": cat_margins,
        "discount_buckets": discount_buckets,
        "products": products,
        "experiments": experiments,
    })


@bp.post("/simulate")
@require_auth
def simulate_price():
    body = request.get_json(silent=True) or {}
    product_id = int(body.get("product_id") or 0)
    discount_pct = float(body.get("discount_pct") or 0)
    custom_price = body.get("proposed_price")

    prod = query_one(
        """SELECT p.product_id, p.product_name, p.cost_price, p.unit_price, p.mrp, p.elasticity,
                  COALESCE(SUM(si.quantity), 50) AS hist_units
           FROM products p LEFT JOIN sale_items si ON si.product_id = p.product_id
           WHERE p.product_id = %s GROUP BY p.product_id, p.product_name, p.cost_price, p.unit_price, p.mrp, p.elasticity""",
        (product_id,),
    )
    if not prod:
        return jsonify({"error": "Product not found."}), 404

    cur_p = float(prod["unit_price"])
    cost = float(prod["cost_price"])
    elast = float(prod["elasticity"])
    base_units = max(20.0, float(prod["hist_units"]) / 18.0)  # monthly baseline

    new_p = float(custom_price) if custom_price is not None else round(cur_p * (1.0 - discount_pct / 100.0), 2)
    new_p = max(cost * 0.9, new_p)
    price_chg_pct = (new_p - cur_p) / cur_p
    demand_chg_pct = max(-0.75, min(2.5, elast * price_chg_pct))
    new_units = base_units * (1.0 + demand_chg_pct)

    base_rev = base_units * cur_p
    new_rev = new_units * new_p
    base_prof = base_units * (cur_p - cost)
    new_prof = new_units * (new_p - cost)

    return jsonify({
        "product_id": product_id,
        "product_name": prod["product_name"],
        "current_price": cur_p,
        "proposed_price": round(new_p, 2),
        "cost_price": cost,
        "elasticity": elast,
        "base_units_monthly": round(base_units, 1),
        "projected_units_monthly": round(new_units, 1),
        "demand_change_pct": round(demand_chg_pct * 100, 1),
        "revenue_delta": round(new_rev - base_rev, 2),
        "profit_delta": round(new_prof - base_prof, 2),
        "projected_margin_pct": round((new_p - cost) / new_p * 100, 1),
    })


@bp.post("/experiments")
@require_auth
def submit_experiment():
    body = request.get_json(silent=True) or {}
    product_id = int(body.get("product_id") or 0)
    proposed_price = float(body.get("proposed_price") or 0)
    rationale = (body.get("rationale") or "Submitted from Pricing Intelligence Elasticity Workbench").strip()

    sim = query_one("SELECT unit_price, cost_price, elasticity FROM products WHERE product_id = %s", (product_id,))
    if not sim or proposed_price <= 0:
        return jsonify({"error": "Valid product_id and positive proposed_price required."}), 400

    cur_p = float(sim["unit_price"])
    cost = float(sim["cost_price"])
    disc_pct = round(max(0.0, (cur_p - proposed_price) / cur_p * 100.0), 2)
    dem_chg = round(float(sim["elasticity"]) * ((proposed_price - cur_p) / cur_p) * 100.0, 2)
    base_u = 80.0
    new_u = max(5.0, base_u * (1.0 + dem_chg / 100.0))
    rev_delta = round(new_u * proposed_price - base_u * cur_p, 2)
    prof_delta = round(new_u * (proposed_price - cost) - base_u * (cur_p - cost), 2)

    eid = execute(
        """INSERT INTO price_experiments
           (product_id, current_price, proposed_price, discount_pct, est_demand_change_pct,
            est_revenue_delta, est_profit_delta, rationale, status, requested_by)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'Pending Approval',%s) RETURNING experiment_id""",
        (product_id, cur_p, proposed_price, disc_pct, dem_chg, rev_delta, prof_delta, rationale, g.current_user["user_id"]),
        returning_id=True,
    )
    return jsonify({"experiment_id": eid, "message": "Pricing experiment submitted for manager approval."}), 201


@bp.post("/experiments/<int:exp_id>/decision")
@require_roles("admin", "manager")
def decide_experiment(exp_id: int):
    body = request.get_json(silent=True) or {}
    decision = body.get("decision")
    if decision not in ("Approved", "Rejected"):
        return jsonify({"error": "Decision must be 'Approved' or 'Rejected'."}), 400
    exp = query_one("SELECT * FROM price_experiments WHERE experiment_id = %s", (exp_id,))
    if not exp:
        return jsonify({"error": "Experiment not found."}), 404
    now_expr = "NOW()" if get_engine() == "postgresql" else "datetime('now')"
    if decision == "Approved":
        execute(f"UPDATE products SET unit_price = %s WHERE product_id = %s", (exp["proposed_price"], exp["product_id"]))
        execute(f"UPDATE price_experiments SET status = 'Applied', approved_by = %s, reviewed_at = {now_expr} WHERE experiment_id = %s", (g.current_user["user_id"], exp_id))
        return jsonify({"message": f"Price change approved and applied (₹{exp['proposed_price']})."})
    execute(f"UPDATE price_experiments SET status = 'Rejected', approved_by = %s, reviewed_at = {now_expr} WHERE experiment_id = %s", (g.current_user["user_id"], exp_id))
    return jsonify({"message": "Pricing experiment rejected."})
