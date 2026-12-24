"""Product Relationship Discovery (Market Basket Analysis) routes."""
from __future__ import annotations

import json
from flask import Blueprint, jsonify, request
from backend.auth import require_auth
from backend.db import query_all, query_one

bp = Blueprint("discovery", __name__, url_prefix="/api/discovery")


@bp.get("/overview")
@require_auth
def overview():
    min_lift = request.args.get("min_lift", 1.4, type=float)
    rules = query_all(
        """SELECT pa.assoc_id, pa.antecedent_id, pa.consequent_id,
                  p1.product_name AS item_a, c1.category_name AS cat_a, p1.image_color AS color_a, p1.unit_price AS price_a,
                  p2.product_name AS item_b, c2.category_name AS cat_b, p2.image_color AS color_b, p2.unit_price AS price_b,
                  pa.support, pa.confidence, pa.lift, pa.co_occurrence,
                  pa.bundle_discount, pa.est_bundle_lift_rev
           FROM product_associations pa
           JOIN products p1 ON p1.product_id = pa.antecedent_id
           JOIN categories c1 ON c1.category_id = p1.category_id
           JOIN products p2 ON p2.product_id = pa.consequent_id
           JOIN categories c2 ON c2.category_id = p2.category_id
           WHERE pa.lift >= %s
           ORDER BY pa.lift DESC, pa.confidence DESC
           LIMIT 40""",
        (min_lift,),
    )

    # Build lightweight graph nodes & edges for SVG Product Network visualization
    nodes_map = {}
    edges = []
    for r in rules[:20]:
        for pid, name, cat, color in [
            (r["antecedent_id"], r["item_a"], r["cat_a"], r["color_a"]),
            (r["consequent_id"], r["item_b"], r["cat_b"], r["color_b"]),
        ]:
            if pid not in nodes_map:
                nodes_map[pid] = {"id": pid, "label": name[:22], "full_name": name, "category": cat, "color": color or "#6366F1", "degree": 0}
            nodes_map[pid]["degree"] += 1
        edges.append({
            "source": r["antecedent_id"],
            "target": r["consequent_id"],
            "lift": round(float(r["lift"]), 2),
            "confidence": round(float(r["confidence"]) * 100, 1),
            "co_occurrence": r["co_occurrence"],
        })

    reg = query_one("SELECT metrics_json FROM model_registry WHERE model_key = 'market_basket'")
    meta = json.loads(reg["metrics_json"]) if reg and isinstance(reg["metrics_json"], str) else (reg["metrics_json"] if reg else {})

    return jsonify({
        "rules": rules,
        "graph": {"nodes": list(nodes_map.values()), "edges": edges},
        "summary": {
            "total_rules": len(rules),
            "total_bundle_opportunity": round(sum(float(r["est_bundle_lift_rev"]) for r in rules), 2),
            "max_lift": round(max((float(r["lift"]) for r in rules), default=0.0), 2),
            "avg_confidence_pct": round(sum(float(r["confidence"]) for r in rules) / max(1, len(rules)) * 100, 1),
            "baskets_analyzed": meta.get("baskets_analyzed", 0),
        },
    })
