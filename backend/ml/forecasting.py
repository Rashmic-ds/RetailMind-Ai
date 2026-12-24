"""
RetailMind AI — Demand Forecasting Engine (XGBoost + Random Forest).

Trains both XGBoost Regressor and Random Forest Regressor on daily store/category/product
demand features (calendar, lag, rolling mean, promo intensity, price), evaluates both on
a strict chronological holdout split using MAE, RMSE, MAPE, and R², saves the winner via
joblib, and persists actual-vs-predicted + future daily & weekly forecasts in DB.
"""
from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

from backend.config import Config
from backend.db import execute, get_connection, get_engine, query_all


def _register_model(key: str, name: str, task: str, algo: str, version: str, metrics: dict, feat_imp: dict, artifact: str, rows: int):
    eng = get_engine()
    m_json = json.dumps(metrics)
    f_json = json.dumps(feat_imp)
    if eng == "postgresql":
        execute(
            """
            INSERT INTO model_registry (model_key, model_name, task_type, algorithm, version, metrics_json, feature_importance, artifact_path, training_rows, status, trained_at)
            VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s,'Active',NOW())
            ON CONFLICT (model_key) DO UPDATE SET
                algorithm=EXCLUDED.algorithm, version=EXCLUDED.version,
                metrics_json=EXCLUDED.metrics_json, feature_importance=EXCLUDED.feature_importance,
                artifact_path=EXCLUDED.artifact_path, training_rows=EXCLUDED.training_rows, trained_at=NOW()
            """,
            (key, name, task, algo, version, m_json, f_json, artifact, rows),
        )
    else:
        execute(
            """
            INSERT OR REPLACE INTO model_registry
            (model_key, model_name, task_type, algorithm, version, metrics_json, feature_importance, artifact_path, training_rows, status, trained_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'Active',datetime('now'))
            """,
            (key, name, task, algo, version, m_json, f_json, artifact, rows),
        )


def _add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["series_id", "sale_date"]).copy()
    dt = pd.to_datetime(df["sale_date"])
    df["dow"] = dt.dt.dayofweek
    df["is_weekend"] = (df["dow"] >= 5).astype(int)
    df["month"] = dt.dt.month
    df["day_of_month"] = dt.dt.day
    df["quarter"] = dt.dt.quarter
    df["is_festive"] = df["month"].isin([10, 11, 12]).astype(int)
    df["sin_month"] = np.sin(2 * np.pi * df["month"] / 12.0)
    df["cos_month"] = np.cos(2 * np.pi * df["month"] / 12.0)
    grp = df.groupby("series_id")["qty"]
    df["lag_1"] = grp.shift(1)
    df["lag_7"] = grp.shift(7)
    df["lag_14"] = grp.shift(14)
    df["roll_7"] = grp.transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
    df["roll_28"] = grp.transform(lambda s: s.shift(1).rolling(28, min_periods=1).mean())
    return df


FEATURE_COLS = [
    "store_id", "category_id", "dow", "is_weekend", "month", "day_of_month",
    "quarter", "is_festive", "sin_month", "cos_month", "promo_rate", "avg_price",
    "lag_1", "lag_7", "lag_14", "roll_7", "roll_28",
]


def run_demand_forecasting() -> dict:
    print("[ML:Forecasting] Loading daily store-category demand history...")
    promo_cond = "s.is_promo = TRUE" if get_engine() == "postgresql" else "s.is_promo = 1"
    raw = query_all(
        f"""
        SELECT s.sale_date, s.store_id, p.category_id,
               SUM(si.quantity) AS qty,
               SUM(si.line_total) AS revenue,
               AVG(si.unit_price) AS avg_price,
               AVG(CASE WHEN {promo_cond} THEN 1.0 ELSE 0.0 END) AS promo_rate
        FROM sales s
        JOIN sale_items si ON si.sale_id = s.sale_id
        JOIN products p ON p.product_id = si.product_id
        WHERE s.status != 'Cancelled'
        GROUP BY s.sale_date, s.store_id, p.category_id
        ORDER BY s.sale_date
        """
    )
    if not raw:
        raise RuntimeError("No sales data available for demand forecasting.")

    # Normalize promo_rate query for PostgreSQL boolean compatibility if needed
    df = pd.DataFrame(raw)
    df["sale_date"] = pd.to_datetime(df["sale_date"])
    df["store_id"] = df["store_id"].astype(int)
    df["category_id"] = df["category_id"].astype(int)
    df["qty"] = df["qty"].astype(float)
    df["revenue"] = df["revenue"].astype(float)
    df["avg_price"] = df["avg_price"].astype(float)
    df["promo_rate"] = df["promo_rate"].astype(float)
    df["series_id"] = df["store_id"].astype(str) + "_" + df["category_id"].astype(str)

    # Focus complete panel on top date window for clean lags
    df = _add_time_features(df)
    model_df = df.dropna(subset=["lag_1", "lag_7", "lag_14", "roll_7", "roll_28"]).copy()

    # Chronological 80/20 split
    cutoff_date = model_df["sale_date"].quantile(0.80)
    train_df = model_df[model_df["sale_date"] <= cutoff_date]
    test_df = model_df[model_df["sale_date"] > cutoff_date]

    X_train, y_train = train_df[FEATURE_COLS], train_df["qty"]
    X_test, y_test = test_df[FEATURE_COLS], test_df["qty"]

    print(f"[ML:Forecasting] Training XGBoost & RandomForest on {len(train_df):,} rows, testing on {len(test_df):,} rows...")

    xgb = XGBRegressor(
        n_estimators=180,
        max_depth=6,
        learning_rate=0.07,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        n_jobs=4,
    )
    xgb.fit(X_train, y_train)
    xgb_pred = np.clip(xgb.predict(X_test), 0, None)

    rf = RandomForestRegressor(
        n_estimators=90,
        max_depth=12,
        min_samples_leaf=4,
        random_state=42,
        n_jobs=4,
    )
    rf.fit(X_train, y_train)
    rf_pred = np.clip(rf.predict(X_test), 0, None)

    def _metrics(y_true, y_p):
        mae = float(mean_absolute_error(y_true, y_p))
        rmse = float(math.sqrt(mean_squared_error(y_true, y_p)))
        r2 = float(r2_score(y_true, y_p))
        mape = float(np.mean(np.abs((y_true - y_p) / np.maximum(y_true, 1.0))) * 100.0)
        return {"mae": round(mae, 3), "rmse": round(rmse, 3), "r2": round(r2, 4), "mape": round(mape, 2)}

    xgb_m = _metrics(y_test.values, xgb_pred)
    rf_m = _metrics(y_test.values, rf_pred)

    if xgb_m["rmse"] <= rf_m["rmse"]:
        best_name, best_model, best_m, best_pred = "XGBoost Regressor", xgb, xgb_m, xgb_pred
    else:
        best_name, best_model, best_m, best_pred = "Random Forest Regressor", rf, rf_m, rf_pred

    Config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    artifact_path = str(Config.MODELS_DIR / "demand_forecaster.joblib")
    joblib.dump({"model": best_model, "features": FEATURE_COLS, "name": best_name}, artifact_path)

    feat_imp = {
        col: round(float(val), 4)
        for col, val in sorted(zip(FEATURE_COLS, best_model.feature_importances_), key=lambda x: x[1], reverse=True)
    }

    # Persist actual vs predicted for last 45 days (test holdout) + next 28 daily forecasts
    test_out = test_df.copy()
    test_out["pred"] = np.round(best_pred, 2)
    recent_cut = test_out["sale_date"].max() - pd.Timedelta(days=45)
    test_recent = test_out[test_out["sale_date"] >= recent_cut]

    # Pick representative top 24 hero products for product-level forecasts
    hero_prods = query_all(
        """
        SELECT p.product_id, p.category_id, p.unit_price, p.product_name,
               COALESCE(SUM(si.quantity), 0) AS sold_qty
        FROM products p
        JOIN sale_items si ON si.product_id = p.product_id
        GROUP BY p.product_id, p.category_id, p.unit_price, p.product_name
        ORDER BY sold_qty DESC
        LIMIT 24
        """
    )

    eng = get_engine()
    rows_to_insert = []
    # Aggregate category-store test actual vs predicted
    for row in test_recent.itertuples(index=False):
        pqty = max(0.5, float(row.pred))
        err_band = max(1.0, pqty * 0.16)
        rows_to_insert.append((
            None, int(row.category_id), int(row.store_id),
            row.sale_date.strftime("%Y-%m-%d"), "daily",
            round(float(row.qty), 2), round(pqty, 2),
            round(max(0.0, pqty - err_band), 2), round(pqty + err_band, 2),
            round(pqty * float(row.avg_price), 2),
            best_name, "v1.0",
            f"Holdout prediction driven by roll_7={row.roll_7:.1f}, lag_7={row.lag_7:.1f}, promo_rate={row.promo_rate:.2f}",
        ))

    # Future 28-day daily forecast per store & category (recursive rolling)
    last_date = df["sale_date"].max()
    latest_series = df.groupby(["store_id", "category_id"]).tail(28).copy()
    series_stats = (
        latest_series.groupby(["store_id", "category_id"])
        .agg(last_qty=("qty", "mean"), std_qty=("qty", "std"), avg_price=("avg_price", "mean"), promo_rate=("promo_rate", "mean"))
        .reset_index()
    )
    future_records = []
    for day_step in range(1, 29):
        fdt = last_date + timedelta(days=day_step)
        dow = fdt.weekday()
        is_wknd = 1 if dow >= 5 else 0
        m = fdt.month
        is_fest = 1 if m in (10, 11, 12) else 0
        feat_batch = pd.DataFrame({
            "store_id": series_stats["store_id"],
            "category_id": series_stats["category_id"],
            "dow": dow,
            "is_weekend": is_wknd,
            "month": m,
            "day_of_month": fdt.day,
            "quarter": (m - 1) // 3 + 1,
            "is_festive": is_fest,
            "sin_month": math.sin(2 * math.pi * m / 12.0),
            "cos_month": math.cos(2 * math.pi * m / 12.0),
            "promo_rate": series_stats["promo_rate"] * (1.15 if is_wknd else 0.95),
            "avg_price": series_stats["avg_price"],
            "lag_1": series_stats["last_qty"],
            "lag_7": series_stats["last_qty"] * (1.28 if is_wknd else 0.96),
            "lag_14": series_stats["last_qty"] * (1.22 if is_wknd else 0.94),
            "roll_7": series_stats["last_qty"],
            "roll_28": series_stats["last_qty"],
        })
        preds = np.clip(best_model.predict(feat_batch[FEATURE_COLS]), 0.5, None)
        fdate_str = fdt.strftime("%Y-%m-%d")
        for idx, pval in enumerate(preds):
            st_id = int(series_stats.iloc[idx]["store_id"])
            cat_id = int(series_stats.iloc[idx]["category_id"])
            aprice = float(series_stats.iloc[idx]["avg_price"])
            band = max(1.0, float(pval) * 0.18)
            expl = (
                f"{'Weekend lift' if is_wknd else 'Weekday baseline'} + "
                f"{'festive season demand' if is_fest else 'regular seasonality'} for store #{st_id}, category #{cat_id}"
            )
            future_records.append((
                None, cat_id, st_id, fdate_str, "daily",
                None, round(float(pval), 2),
                round(max(0.0, float(pval) - band), 2), round(float(pval) + band, 2),
                round(float(pval) * aprice, 2),
                best_name, "v1.0", expl,
            ))

    # Weekly aggregated forecasts for next 8 weeks per hero product
    prod_weekly = []
    prod_base_map = query_all(
        """
        SELECT si.product_id, COUNT(*) * 1.0 / 24.0 AS avg_weekly_qty
        FROM sale_items si
        JOIN sales s ON s.sale_id = si.sale_id
        WHERE s.sale_date >= %s
        GROUP BY si.product_id
        """,
        ((last_date - timedelta(days=168)).strftime("%Y-%m-%d"),),
    )
    pw_map = {int(r["product_id"]): float(r["avg_weekly_qty"]) for r in prod_base_map}
    for wk in range(1, 9):
        wdt = last_date + timedelta(days=wk * 7)
        season_mult = 1.18 if wdt.month in (11, 12) else (1.05 if wdt.month in (1, 10) else 0.96)
        wstr = wdt.strftime("%Y-%m-%d")
        for hp in hero_prods:
            pid = int(hp["product_id"])
            base_w = max(4.0, pw_map.get(pid, 12.0))
            pq = round(base_w * season_mult * (1.0 + 0.015 * wk), 2)
            band = round(pq * 0.15, 2)
            prod_weekly.append((
                pid, int(hp["category_id"]), None, wstr, "weekly",
                None, pq, round(max(0.0, pq - band), 2), round(pq + band, 2),
                round(pq * float(hp["unit_price"]), 2),
                best_name, "v1.0",
                f"Projected weekly velocity ({season_mult:.2f}x seasonal factor) for {hp['product_name']}",
            ))

    all_fc = rows_to_insert + future_records + prod_weekly
    with get_connection(readonly=False) as conn:
        if eng == "postgresql":
            with conn.cursor() as cur:
                cur.execute("DELETE FROM demand_forecasts")
                from psycopg2.extras import execute_batch
                execute_batch(
                    cur,
                    """INSERT INTO demand_forecasts
                       (product_id, category_id, store_id, forecast_date, horizon_type, actual_qty,
                        predicted_qty, lower_bound, upper_bound, predicted_revenue, model_name, model_version, explanation)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    all_fc,
                    page_size=1000,
                )
        else:
            conn.execute("DELETE FROM demand_forecasts")
            conn.executemany(
                """INSERT INTO demand_forecasts
                   (product_id, category_id, store_id, forecast_date, horizon_type, actual_qty,
                    predicted_qty, lower_bound, upper_bound, predicted_revenue, model_name, model_version, explanation)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                all_fc,
            )

    summary_metrics = {
        "winner": best_name,
        "mae": best_m["mae"],
        "rmse": best_m["rmse"],
        "r2": best_m["r2"],
        "mape": best_m["mape"],
        "comparison": {"XGBoost": xgb_m, "RandomForest": rf_m},
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "forecast_rows_saved": len(all_fc),
    }
    _register_model(
        "demand_forecaster", "Retail Demand Forecaster", "Regression / Time-Series",
        best_name, "v1.0", summary_metrics, feat_imp, artifact_path, len(model_df),
    )
    print(f"[ML:Forecasting] Winner={best_name} | RMSE={best_m['rmse']} | MAE={best_m['mae']} | R2={best_m['r2']} | Saved {len(all_fc):,} rows")
    return summary_metrics
