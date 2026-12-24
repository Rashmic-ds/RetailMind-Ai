"""
RetailMind AI — Retail Risk Radar (Isolation Forest Anomaly Detection + Rules).

Detects:
  - Unusual Transaction / Sales Drop anomalies via Isolation Forest
  - High Return Rate spikes by product
  - Critical Stock Shortage risks across high-velocity SKUs
  - Abnormal Inventory Overstock anomalies
  - High-value Customer Churn surges
"""
from __future__ import annotations

import json
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from backend.config import Config
from backend.db import execute, get_connection, get_engine, query_all


def run_risk_detection() -> dict:
    print("[ML:Anomaly] Running Isolation Forest + Retail Risk Rules...")
    alerts = []
    idx_counter = 1

    def _add(rtype, sev, score, title, prod_id, store_id, cat_id, method, expl, action, metric, base):
        nonlocal idx_counter
        alerts.append((
            f"RSK-{idx_counter:04d}", rtype, sev, round(float(np.clip(score, 10, 99)), 1),
            title, prod_id, store_id, cat_id, method, expl, action,
            round(float(metric), 2) if metric is not None else None,
            round(float(base), 2) if base is not None else None,
            "Open",
        ))
        idx_counter += 1

    # 1. Isolation Forest on Store x Date daily metrics
    daily = query_all(
        """
        SELECT sale_date, store_id, COUNT(*) AS orders, SUM(total_amount) AS revenue,
               AVG(total_amount) AS aov, SUM(discount_amount) AS discounts
        FROM sales
        WHERE status != 'Cancelled'
        GROUP BY sale_date, store_id
        ORDER BY sale_date
        """
    )
    df_d = pd.DataFrame(daily)
    df_d["orders"] = df_d["orders"].astype(float)
    df_d["revenue"] = df_d["revenue"].astype(float)
    df_d["aov"] = df_d["aov"].astype(float)
    df_d["disc_rate"] = np.where(df_d["revenue"] > 0, df_d["discounts"].astype(float) / df_d["revenue"], 0.0)

    feat_cols = ["orders", "revenue", "aov", "disc_rate"]
    iso = IsolationForest(n_estimators=150, contamination=0.025, random_state=42)
    df_d["anomaly"] = iso.fit_predict(df_d[feat_cols])
    df_d["score"] = -iso.decision_function(df_d[feat_cols])

    store_medians = df_d.groupby("store_id")["revenue"].median().to_dict()
    recent_anom = df_d[df_d["anomaly"] == -1].sort_values("score", ascending=False).head(12)
    for row in recent_anom.itertuples(index=False):
        med = float(store_medians.get(row.store_id, row.revenue))
        is_drop = row.revenue < med * 0.72
        rtype = "Sales Drop" if is_drop else "Unusual Transaction"
        sev = "High" if abs(row.revenue - med) / max(med, 1) > 0.45 else "Medium"
        rscore = min(96, 62 + float(row.score) * 180)
        _add(
            rtype, sev, rscore,
            f"{'Sharp revenue drop' if is_drop else 'Unusual sales spike'} at Store #{row.store_id} on {row.sale_date}",
            None, int(row.store_id), None, "Isolation Forest",
            f"Daily revenue ₹{row.revenue:,.0f} diverged from store median ₹{med:,.0f} ({row.orders:.0f} orders, {row.disc_rate*100:.1f}% discount rate).",
            "Audit POS activity, promotion stacking, and local footfall/supply events on this date.",
            row.revenue, med,
        )

    # Save Isolation Forest artifact
    Config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    art_path = str(Config.MODELS_DIR / "risk_isolation_forest.joblib")
    joblib.dump({"model": iso, "features": feat_cols}, art_path)

    # 2. Return Spike Detection
    ret_rows = query_all(
        """
        SELECT p.product_id, p.product_name, p.category_id,
               COUNT(DISTINCT si.sale_item_id) AS items_sold,
               COUNT(DISTINCT r.return_id) AS items_returned,
               COALESCE(SUM(r.refund_amount), 0) AS refund_total
        FROM products p
        JOIN sale_items si ON si.product_id = p.product_id
        LEFT JOIN returns r ON r.sale_item_id = si.sale_item_id
        GROUP BY p.product_id, p.product_name, p.category_id
        HAVING COUNT(DISTINCT si.sale_item_id) >= 40
        """
    )
    df_r = pd.DataFrame(ret_rows)
    if not df_r.empty:
        df_r["ret_rate"] = df_r["items_returned"].astype(float) / df_r["items_sold"].astype(float) * 100.0
        base_rate = float(df_r["ret_rate"].median())
        spikes = df_r[df_r["ret_rate"] > max(base_rate * 2.2, 5.5)].sort_values("ret_rate", ascending=False).head(10)
        for row in spikes.itertuples(index=False):
            sev = "Critical" if row.ret_rate >= 11 else "High"
            _add(
                "Return Spike", sev, min(97, 60 + row.ret_rate * 3.0),
                f"Abnormal return spike on {row.product_name}",
                int(row.product_id), None, int(row.category_id), "Statistical Z-Score + Rules",
                f"Return rate reached {row.ret_rate:.1f}% ({row.items_returned}/{row.items_sold} units, ₹{row.refund_total:,.0f} refunded) vs catalog median {base_rate:.1f}%.",
                "Inspect supplier QA batch, pause promotion, and review defect descriptions.",
                row.ret_rate, base_rate,
            )

    # 3. Critical Stock Shortages (high velocity SKUs)
    stock_risks = query_all(
        """
        SELECT i.store_id, st.store_name, i.product_id, p.product_name, p.category_id,
               i.stock_qty, i.reorder_point, i.avg_daily_sales, i.days_of_supply
        FROM inventory i
        JOIN stores st ON st.store_id = i.store_id
        JOIN products p ON p.product_id = i.product_id
        WHERE i.stock_status = 'Critical'
        ORDER BY i.avg_daily_sales DESC
        LIMIT 12
        """
    )
    for row in stock_risks:
        sev = "Critical" if float(row["days_of_supply"]) < 3.5 else "High"
        _add(
            "Stock Shortage", sev, 92 if sev == "Critical" else 79,
            f"Stockout imminent: {row['product_name']} at {row['store_name']}",
            int(row["product_id"]), int(row["store_id"]), int(row["category_id"]), "Inventory Risk Engine",
            f"Only {row['stock_qty']} units left ({row['days_of_supply']} days of supply at {row['avg_daily_sales']}/day velocity; ROP={row['reorder_point']}).",
            "Approve emergency replenishment PO or transfer stock from nearest healthy store.",
            row["stock_qty"], row["reorder_point"],
        )

    # 4. Overstock Inventory Anomaly
    over_risks = query_all(
        """
        SELECT i.store_id, st.store_name, i.product_id, p.product_name, p.category_id,
               i.stock_qty, i.max_capacity, i.days_of_supply, ROUND(i.stock_qty * p.cost_price, 2) AS tied_capital
        FROM inventory i
        JOIN stores st ON st.store_id = i.store_id
        JOIN products p ON p.product_id = i.product_id
        WHERE i.stock_status = 'Overstock'
        ORDER BY i.stock_qty * p.cost_price DESC
        LIMIT 6
        """
    )
    for row in over_risks:
        _add(
            "Inventory Anomaly", "Medium", 58,
            f"Excess capital tied in {row['product_name']} ({row['store_name']})",
            int(row["product_id"]), int(row["store_id"]), int(row["category_id"]), "Capital Efficiency Rule",
            f"{row['stock_qty']} units stocked ({row['days_of_supply']} days of supply), locking ₹{float(row['tied_capital']):,.0f} working capital.",
            "Trigger targeted 15% markdown or cross-sell bundle to accelerate inventory turn.",
            row["tied_capital"], row["max_capacity"],
        )

    # 5. Customer Churn Surge
    churn_agg = query_all(
        """
        SELECT c.preferred_store_id AS store_id, s.store_name,
               COUNT(*) AS high_risk_count, SUM(cs.clv_estimate) AS at_risk_clv
        FROM customer_segments cs
        JOIN customers c ON c.customer_id = cs.customer_id
        JOIN stores s ON s.store_id = c.preferred_store_id
        WHERE cs.churn_risk IN ('Critical', 'High')
        GROUP BY c.preferred_store_id, s.store_name
        ORDER BY at_risk_clv DESC
        LIMIT 5
        """
    )
    for row in churn_agg:
        _add(
            "Churn Surge", "High", 81,
            f"Elevated churn exposure at {row['store_name']}",
            None, int(row["store_id"]), None, "Random Forest Churn Monitor",
            f"{row['high_risk_count']:,} customers flagged High/Critical churn risk, exposing ₹{float(row['at_risk_clv']):,.0f} projected CLV.",
            "Launch segmented loyalty reactivation campaign with personalized coupons.",
            row["at_risk_clv"], 0,
        )

    eng = get_engine()
    with get_connection(readonly=False) as conn:
        if eng == "postgresql":
            from psycopg2.extras import execute_batch
            with conn.cursor() as cur:
                cur.execute("DELETE FROM recommendations WHERE linked_alert_id IS NOT NULL")
                cur.execute("DELETE FROM risk_alerts")
                execute_batch(
                    cur,
                    """INSERT INTO risk_alerts
                       (alert_code, risk_type, severity, risk_score, title, product_id, store_id,
                        category_id, detection_method, explanation, suggested_action, metric_value, baseline_value, status)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    alerts,
                )
        else:
            conn.execute("UPDATE recommendations SET linked_alert_id = NULL")
            conn.execute("DELETE FROM risk_alerts")
            conn.executemany(
                """INSERT INTO risk_alerts
                   (alert_code, risk_type, severity, risk_score, title, product_id, store_id,
                    category_id, detection_method, explanation, suggested_action, metric_value, baseline_value, status)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                alerts,
            )

    metrics = {
        "alerts_generated": len(alerts),
        "isolation_forest_anomalies": int((df_d["anomaly"] == -1).sum()),
        "samples_analyzed": int(len(df_d)),
        "contamination": 0.025,
    }
    if eng == "postgresql":
        execute(
            """INSERT INTO model_registry (model_key, model_name, task_type, algorithm, version, metrics_json, artifact_path, training_rows, status, trained_at)
               VALUES ('risk_isolation_forest','Retail Anomaly Detector','Anomaly Detection','Isolation Forest','v1.0',%s::jsonb,%s,%s,'Active',NOW())
               ON CONFLICT (model_key) DO UPDATE SET metrics_json=EXCLUDED.metrics_json, trained_at=NOW()""",
            (json.dumps(metrics), art_path, len(df_d)),
        )
    else:
        execute(
            """INSERT OR REPLACE INTO model_registry (model_key, model_name, task_type, algorithm, version, metrics_json, artifact_path, training_rows, status, trained_at)
               VALUES ('risk_isolation_forest','Retail Anomaly Detector','Anomaly Detection','Isolation Forest','v1.0',%s,%s,%s,'Active',datetime('now'))""",
            (json.dumps(metrics), art_path, len(df_d)),
        )

    print(f"[ML:Anomaly] Saved {len(alerts)} risk alerts ({metrics['isolation_forest_anomalies']} IF anomalies).")
    return metrics
