# RetailMind AI

> **“Think Smarter. Predict Better. Retail Smarter.”**  
> **AI-Powered Retail Demand Prediction, Inventory Optimization and Customer Intelligence Platform**

---

## Overview

RetailMind AI is a full-stack commercial-grade retail intelligence SaaS platform combining **advanced SQL & PostgreSQL**, **real Python Machine Learning pipelines**, **Flask REST APIs**, **ReportLab PDF exports**, a **Gemini-ready read-only NL-to-SQL AI Assistant**, and a **dual-theme animated web dashboard**.

### Signature Innovation — Retail Decision Intelligence Loop
Every module connects into a closed autonomous loop:  
**`DETECT → PREDICT → EXPLAIN → RECOMMEND → EVALUATE`**

---

## Dataset Scale (Generated & Loaded)

| Table | Row Count | Notes |
|---|---|---|
| `customers` | **20,000** | Demographics, loyalty tiers, regions |
| `products` | **5,000** | 10 categories, cost/price/MRP, elasticity, seasonality |
| `sales` | **100,000** | 18 months with weekend, seasonal & festive trends |
| `sale_items` | **200,000** | Embedded real co-purchase bundle affinities |
| `returns` | **5,072** | Targeted defect spikes for anomaly detection |
| `inventory` | **17,250** | Velocity-calibrated Critical/Low/Healthy/Overstock states |
| `stores` | **12** | Across North, South, East, West & Central regions |
| `suppliers` | **45** | Lead times & reliability scores |
| `customer_segments` | **20,000** | RFM, K-Means clusters, Random Forest churn, 12-mo CLV |
| `demand_forecasts` | **8,830+** | XGBoost holdout + 28d daily + 8-week product forecasts |

---

## AI / ML Models Trained (`train_models.py`)

| Module | Algorithm | Metrics Logged in `model_registry` |
|---|---|---|
| Demand Forecasting | **XGBoost Regressor** vs **Random Forest** | MAE, RMSE, MAPE, R² + Feature Importance |
| Customer Segmentation | **K-Means (`k=5`)** + RFM Quintiles | Silhouette Score, Inertia |
| Customer Churn Predictor | **Random Forest Classifier** | ROC-AUC, F1, Precision, Recall |
| Retail Risk Radar | **Isolation Forest** + Business Rules | Anomaly Count, Risk Score (0–100) |
| Product Discovery | **Apriori / Co-Occurrence Mining** | Support, Confidence, Lift, Bundle Revenue |

---

## Demo Accounts (bcrypt-hashed passwords)

| Role | Email | Password |
|---|---|---|
| Admin | `admin@retailmind.ai` | `Admin@123` |
| Store Manager | `manager@retailmind.ai` | `Manager@123` |
| Analyst | `analyst@retailmind.ai` | `Analyst@123` |

---

## Quick Start (Local)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment (optional for PostgreSQL & Gemini API)
copy .env.example .env

# 3. Initialize schema & generate synthetic dataset (20k / 5k / 100k / 200k)
python setup_db.py --seed

# 4. Train all ML pipelines and persist predictions
python train_models.py

# 5. Start the Flask application
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

---

## Connecting PostgreSQL (Primary Production Database)

All advanced PostgreSQL SQL scripts are included in `database/`:
- `database/schema.sql` — 22 normalized tables with PK, FK, UNIQUE & CHECK constraints
- `database/indexes.sql` — B-Tree, composite, partial & GIN trigram indexes
- `database/views.sql` — CTE & window function analytical views (`LAG`, `RANK`, `SUM OVER`)
- `database/functions_triggers.sql` — PL/pgSQL functions, triggers & transactional stored procedure
- `database/readonly_role.sql` — Least-privilege `retailmind_readonly` role for AI Assistant

To switch to PostgreSQL:
1. Create database `retailmind_ai` in PostgreSQL.
2. Set `DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/retailmind_ai` in `.env`.
3. Optionally run `database/readonly_role.sql` and set `READONLY_DATABASE_URL`.
4. Run `python setup_db.py --seed` and `python train_models.py`.

> **Transparency Note:** If PostgreSQL is unavailable or `DATABASE_URL` is unset, RetailMind AI automatically runs its **SQLite Local Mirror** (`database/retailmind_local.db`) and clearly displays the active engine badge in the sidebar and Settings page.

---

## Enabling Google Gemini NL-to-SQL

Set in `.env`:
```env
GEMINI_API_KEY=your-google-ai-studio-api-key
GEMINI_MODEL=gemini-2.0-flash
```
When `GEMINI_API_KEY` is absent, the AI Assistant transparently displays a notice and uses its local semantic NL-to-SQL engine against the **live database** — still strictly enforced through `backend/sql_guard.py` (SELECT/WITH only, allowlisted tables, comment blocking, query timeout, and 200-row cap).

---

## Running Tests

```bash
pytest -v
```

---

## Project Structure

- `app.py` — Flask app & SPA server
- `setup_db.py` — Automated schema initializer
- `generate_data.py` — Vectorized synthetic retail dataset generator
- `train_models.py` — Master ML training pipeline
- `database/` — PostgreSQL DDL, indexes, views, triggers, read-only role & SQLite mirror
- `backend/` — Config, unified DB adapter, bcrypt/JWT auth, SQL Guard, Gemini service, PDF generator, ML modules & 14 Flask API blueprints
- `frontend/` — Original SVG branding, light/dark CSS design system, reusable JS utilities & 14 interactive SPA pages
- `models/` — Saved joblib ML artifacts & training metrics summary
- `tests/` — Automated pytest verification suite
