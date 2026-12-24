"""
RetailMind AI — Master ML Training & Persistence Pipeline.

Executes all 6 AI/ML intelligence modules sequentially and saves both
joblib model artifacts (models/) and real prediction tables in the database.
"""
from __future__ import annotations

import json
import time

from backend.config import Config
from backend.db import init_engine
from backend.ml.anomaly import run_risk_detection
from backend.ml.churn import run_churn_and_persist
from backend.ml.decision_loop import run_decision_loop
from backend.ml.forecasting import run_demand_forecasting
from backend.ml.market_basket import run_market_basket
from backend.ml.segmentation import run_customer_segmentation


def train_all() -> dict:
    t0 = time.perf_counter()
    init_engine()
    Config.MODELS_DIR.mkdir(parents=True, exist_ok=True)

    summary = {}
    summary["forecasting"] = run_demand_forecasting()
    seg_df = run_customer_segmentation()
    summary["churn"] = run_churn_and_persist(seg_df)
    summary["market_basket"] = run_market_basket()
    summary["risk_radar"] = run_risk_detection()
    summary["decision_loop"] = run_decision_loop()
    summary["elapsed_seconds"] = round(time.perf_counter() - t0, 2)

    (Config.MODELS_DIR / "training_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[train_models] All ML models trained & persisted in {summary['elapsed_seconds']}s.")
    return summary


if __name__ == "__main__":
    train_all()
