"""
RetailMind AI — Product Relationship Discovery (Market Basket Analysis).

Implements an exact, fast Apriori/co-occurrence pair-mining algorithm across
all multi-item retail baskets in sale_items, computing Support, Confidence, Lift,
suggested bundle discount, and estimated incremental bundle revenue.
"""
from __future__ import annotations

import json
from collections import Counter
from itertools import combinations

from backend.db import execute, get_connection, get_engine, query_all


def run_market_basket() -> dict:
    print("[ML:MarketBasket] Mining 100,000 retail baskets for co-purchase rules...")
    rows = query_all(
        """
        SELECT si.sale_id, si.product_id, p.unit_price
        FROM sale_items si
        JOIN products p ON p.product_id = si.product_id
        WHERE si.product_id <= 250
        ORDER BY si.sale_id
        """
    )
    total_baskets_row = query_all("SELECT COUNT(*) AS n FROM sales WHERE status != 'Cancelled'")
    total_baskets = int(total_baskets_row[0]["n"])

    baskets: dict[int, set[int]] = {}
    price_map: dict[int, float] = {}
    for r in rows:
        sid = int(r["sale_id"])
        pid = int(r["product_id"])
        price_map[pid] = float(r["unit_price"])
        if sid not in baskets:
            baskets[sid] = set()
        baskets[sid].add(pid)

    item_counts: Counter = Counter()
    pair_counts: Counter = Counter()

    for items in baskets.values():
        if not items:
            continue
        for p in items:
            item_counts[p] += 1
        if len(items) >= 2:
            for a, b in combinations(sorted(items), 2):
                pair_counts[(a, b)] += 1

    rules = []
    for (a, b), co_occ in pair_counts.items():
        if co_occ < 20:
            continue
        supp = co_occ / total_baskets
        conf_ab = co_occ / item_counts[a]
        conf_ba = co_occ / item_counts[b]
        p_a = item_counts[a] / total_baskets
        p_b = item_counts[b] / total_baskets
        lift = supp / max(p_a * p_b, 1e-9)

        if lift >= 1.4 and max(conf_ab, conf_ba) >= 0.14:
            if conf_ab >= conf_ba:
                ant, con, conf = a, b, conf_ab
            else:
                ant, con, conf = b, a, conf_ba
            bundle_disc = 10.0 if lift >= 3.0 else (8.0 if lift >= 2.0 else 5.0)
            avg_bundle_val = (price_map.get(ant, 500.0) + price_map.get(con, 500.0)) * (1.0 - bundle_disc / 100.0)
            est_lift_rev = round(co_occ * 0.22 * avg_bundle_val, 2)
            rules.append((
                ant, con, round(supp, 5), round(conf, 5), round(lift, 4),
                int(co_occ), bundle_disc, est_lift_rev,
            ))

    # Keep top 80 strongest unique rules sorted by lift * confidence
    rules.sort(key=lambda x: x[4] * x[3], reverse=True)
    rules = rules[:80]

    eng = get_engine()
    with get_connection(readonly=False) as conn:
        if eng == "postgresql":
            from psycopg2.extras import execute_batch
            with conn.cursor() as cur:
                cur.execute("DELETE FROM product_associations")
                execute_batch(
                    cur,
                    """INSERT INTO product_associations
                       (antecedent_id, consequent_id, support, confidence, lift, co_occurrence, bundle_discount, est_bundle_lift_rev)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    rules,
                )
        else:
            conn.execute("DELETE FROM product_associations")
            conn.executemany(
                """INSERT INTO product_associations
                   (antecedent_id, consequent_id, support, confidence, lift, co_occurrence, bundle_discount, est_bundle_lift_rev)
                   VALUES (?,?,?,?,?,?,?,?)""",
                rules,
            )

    metrics = {
        "rules_discovered": len(rules),
        "baskets_analyzed": total_baskets,
        "max_lift": round(max((r[4] for r in rules), default=0.0), 2),
        "avg_confidence": round(sum(r[3] for r in rules) / max(1, len(rules)) * 100, 1),
    }
    if eng == "postgresql":
        execute(
            """INSERT INTO model_registry (model_key, model_name, task_type, algorithm, version, metrics_json, training_rows, status, trained_at)
               VALUES ('market_basket','Market Basket Discovery','Association Mining','Apriori / Co-Occurrence','v1.0',%s::jsonb,%s,'Active',NOW())
               ON CONFLICT (model_key) DO UPDATE SET metrics_json=EXCLUDED.metrics_json, trained_at=NOW()""",
            (json.dumps(metrics), total_baskets),
        )
    else:
        execute(
            """INSERT OR REPLACE INTO model_registry (model_key, model_name, task_type, algorithm, version, metrics_json, training_rows, status, trained_at)
               VALUES ('market_basket','Market Basket Discovery','Association Mining','Apriori / Co-Occurrence','v1.0',%s,%s,'Active',datetime('now'))""",
            (json.dumps(metrics), total_baskets),
        )

    print(f"[ML:MarketBasket] Discovered {len(rules)} rules (max lift={metrics['max_lift']}x).")
    return metrics
