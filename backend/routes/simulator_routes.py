"""What-If Retail Simulator routes (strictly isolated from live business tables)."""
from __future__ import annotations

from flask import Blueprint, jsonify, request
from backend.auth import require_auth
from backend.db import query_one

bp = Blueprint("simulator", __name__, url_prefix="/api/simulator")


@bp.post("/run")
@require_auth
def run_scenario():
    body = request.get_json(silent=True) or {}
    demand_pct = float(body.get("demand_change_pct", 0))
    discount_pct = float(body.get("discount_pct", 0))
    price_change_pct = float(body.get("price_change_pct", 0))
    inventory_change_pct = float(body.get("inventory_change_pct", 0))
    supplier_delay_days = float(body.get("supplier_delay_days", 0))

    # Pull real live baseline (30-day equivalent) from PostgreSQL / SQLite
    base_sales = query_one(
        """SELECT ROUND(SUM(total_amount)/18.0, 2) AS rev,
                  ROUND(SUM(gross_profit)/18.0, 2) AS profit,
                  ROUND(SUM(total_cost)/18.0, 2) AS cost,
                  ROUND(COUNT(*)/18.0, 0) AS orders
           FROM sales WHERE status != 'Cancelled'"""
    )
    base_inv = query_one(
        """SELECT SUM(stock_qty) AS total_stock,
                  AVG(avg_daily_sales) AS avg_vel,
                  SUM(CASE WHEN stock_status IN ('Critical','Low') THEN 1 ELSE 0 END) AS at_risk_skus,
                  COUNT(*) AS total_skus
           FROM inventory"""
    )

    b_rev = float(base_sales["rev"] or 1000000)
    b_cost = float(base_sales["cost"] or 650000)
    b_profit = float(base_sales["profit"] or 350000)
    b_stock = float(base_inv["total_stock"] or 100000)
    b_risk_ratio = float(base_inv["at_risk_skus"] or 100) / max(1.0, float(base_inv["total_skus"] or 1))

    # Effective price multiplier & elasticity impact (-1.25 blended retail elasticity)
    net_price_mult = (1.0 + price_change_pct / 100.0) * (1.0 - discount_pct / 100.0)
    net_price_mult = max(0.4, min(2.0, net_price_mult))
    price_demand_effect = -1.25 * (net_price_mult - 1.0)
    effective_demand_mult = max(0.25, (1.0 + demand_pct / 100.0) * (1.0 + price_demand_effect))

    # Supply constraint factor (inventory availability + supplier lead-time delay)
    avail_stock = b_stock * max(0.2, 1.0 + inventory_change_pct / 100.0)
    delay_penalty = max(0.0, supplier_delay_days * 0.018)
    supply_cap = max(0.45, min(1.0, (avail_stock / max(1.0, b_stock * effective_demand_mult)) - delay_penalty + 0.12))
    realized_units_mult = effective_demand_mult * supply_cap if effective_demand_mult > 1.0 else effective_demand_mult * (1.0 - delay_penalty * 0.45)

    sim_rev = round(b_rev * realized_units_mult * net_price_mult, 2)
    sim_cost = round(b_cost * realized_units_mult, 2)
    sim_profit = round(sim_rev - sim_cost, 2)
    req_inv = round(b_stock * effective_demand_mult * (1.0 + max(0.0, supplier_delay_days) * 0.045), 0)

    stockout_risk_base = round(b_risk_ratio * 100, 1)
    stockout_risk_sim = round(max(1.0, min(98.0, stockout_risk_base * (effective_demand_mult / max(0.4, 1.0 + inventory_change_pct / 100.0)) + supplier_delay_days * 2.1)), 1)

    return jsonify({
        "isolated_simulation": True,
        "inputs": {
            "demand_change_pct": demand_pct,
            "discount_pct": discount_pct,
            "price_change_pct": price_change_pct,
            "inventory_change_pct": inventory_change_pct,
            "supplier_delay_days": supplier_delay_days,
        },
        "baseline": {
            "monthly_revenue": b_rev,
            "monthly_profit": b_profit,
            "demand_index": 100.0,
            "inventory_required": round(b_stock, 0),
            "stockout_risk_pct": stockout_risk_base,
            "margin_pct": round(b_profit / max(1.0, b_rev) * 100, 1),
        },
        "simulated": {
            "monthly_revenue": sim_rev,
            "monthly_profit": sim_profit,
            "demand_index": round(effective_demand_mult * 100, 1),
            "inventory_required": req_inv,
            "stockout_risk_pct": stockout_risk_sim,
            "margin_pct": round(sim_profit / max(1.0, sim_rev) * 100, 1),
        },
        "deltas": {
            "revenue_delta": round(sim_rev - b_rev, 2),
            "revenue_pct": round((sim_rev - b_rev) / max(1.0, b_rev) * 100, 1),
            "profit_delta": round(sim_profit - b_profit, 2),
            "profit_pct": round((sim_profit - b_profit) / max(1.0, b_profit) * 100, 1),
            "inventory_delta": round(req_inv - b_stock, 0),
            "stockout_risk_delta": round(stockout_risk_sim - stockout_risk_base, 1),
        },
    })
