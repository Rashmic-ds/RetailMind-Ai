-- ============================================================================
-- RetailMind AI — SQLite Local Mirror Schema
-- Used automatically ONLY when PostgreSQL DATABASE_URL is not configured.
-- Mirrors all tables, constraints, indexes, triggers and views of schema.sql.
-- ============================================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS users (
    user_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name       TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    role            TEXT NOT NULL DEFAULT 'analyst' CHECK (role IN ('admin', 'manager', 'analyst', 'viewer')),
    department      TEXT DEFAULT 'Retail Intelligence',
    is_active       INTEGER NOT NULL DEFAULT 1,
    last_login_at   TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS stores (
    store_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    store_code      TEXT NOT NULL UNIQUE,
    store_name      TEXT NOT NULL,
    city            TEXT NOT NULL,
    state           TEXT NOT NULL,
    region          TEXT NOT NULL CHECK (region IN ('North', 'South', 'East', 'West', 'Central')),
    store_type      TEXT NOT NULL CHECK (store_type IN ('Flagship', 'Hypermarket', 'Express', 'Outlet')),
    area_sqft       INTEGER NOT NULL CHECK (area_sqft > 0),
    manager_name    TEXT,
    opened_date     TEXT NOT NULL,
    monthly_target  REAL NOT NULL DEFAULT 0 CHECK (monthly_target >= 0),
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS categories (
    category_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    category_code   TEXT NOT NULL UNIQUE,
    category_name   TEXT NOT NULL UNIQUE,
    parent_id       INTEGER REFERENCES categories(category_id) ON DELETE SET NULL,
    department      TEXT NOT NULL,
    target_margin   REAL NOT NULL DEFAULT 25.0 CHECK (target_margin >= 0 AND target_margin <= 95),
    description     TEXT
);

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_code   TEXT NOT NULL UNIQUE,
    supplier_name   TEXT NOT NULL,
    contact_email   TEXT,
    contact_phone   TEXT,
    city            TEXT,
    country         TEXT NOT NULL DEFAULT 'India',
    lead_time_days  INTEGER NOT NULL CHECK (lead_time_days BETWEEN 1 AND 120),
    reliability_score REAL NOT NULL DEFAULT 0.90 CHECK (reliability_score BETWEEN 0 AND 1),
    payment_terms   TEXT DEFAULT 'Net 30',
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS products (
    product_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    sku             TEXT NOT NULL UNIQUE,
    product_name    TEXT NOT NULL,
    brand           TEXT NOT NULL,
    category_id     INTEGER NOT NULL REFERENCES categories(category_id),
    supplier_id     INTEGER NOT NULL REFERENCES suppliers(supplier_id),
    cost_price      REAL NOT NULL CHECK (cost_price > 0),
    unit_price      REAL NOT NULL CHECK (unit_price > 0),
    mrp             REAL NOT NULL CHECK (mrp >= unit_price),
    tax_rate        REAL NOT NULL DEFAULT 18.0 CHECK (tax_rate BETWEEN 0 AND 50),
    seasonality     TEXT NOT NULL DEFAULT 'All-Season',
    elasticity      REAL NOT NULL DEFAULT -1.20 CHECK (elasticity BETWEEN -5.0 AND 0.0),
    reorder_point   INTEGER NOT NULL DEFAULT 25 CHECK (reorder_point >= 0),
    reorder_qty     INTEGER NOT NULL DEFAULT 60 CHECK (reorder_qty > 0),
    image_color     TEXT DEFAULT '#6366F1',
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_code   TEXT NOT NULL UNIQUE,
    full_name       TEXT NOT NULL,
    email           TEXT UNIQUE,
    phone           TEXT,
    gender          TEXT,
    age_group       TEXT,
    city            TEXT NOT NULL,
    region          TEXT NOT NULL,
    preferred_store_id INTEGER REFERENCES stores(store_id),
    loyalty_tier    TEXT NOT NULL DEFAULT 'Bronze',
    signup_date     TEXT NOT NULL,
    acquisition_channel TEXT DEFAULT 'In-Store',
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number  TEXT NOT NULL UNIQUE,
    store_id        INTEGER NOT NULL REFERENCES stores(store_id),
    customer_id     INTEGER NOT NULL REFERENCES customers(customer_id),
    sale_date       TEXT NOT NULL,
    sale_timestamp  TEXT NOT NULL,
    payment_method  TEXT NOT NULL,
    channel         TEXT NOT NULL DEFAULT 'In-Store',
    subtotal        REAL NOT NULL DEFAULT 0,
    discount_amount REAL NOT NULL DEFAULT 0,
    tax_amount      REAL NOT NULL DEFAULT 0,
    total_amount    REAL NOT NULL DEFAULT 0,
    total_cost      REAL NOT NULL DEFAULT 0,
    gross_profit    REAL NOT NULL DEFAULT 0,
    is_promo        INTEGER NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'Completed'
);

CREATE TABLE IF NOT EXISTS sale_items (
    sale_item_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id         INTEGER NOT NULL REFERENCES sales(sale_id) ON DELETE CASCADE,
    product_id      INTEGER NOT NULL REFERENCES products(product_id),
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    unit_price      REAL NOT NULL CHECK (unit_price > 0),
    cost_price      REAL NOT NULL CHECK (cost_price > 0),
    discount_pct    REAL NOT NULL DEFAULT 0,
    line_total      REAL NOT NULL,
    line_profit     REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS returns (
    return_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id         INTEGER NOT NULL REFERENCES sales(sale_id) ON DELETE CASCADE,
    sale_item_id    INTEGER NOT NULL REFERENCES sale_items(sale_item_id) ON DELETE CASCADE,
    product_id      INTEGER NOT NULL REFERENCES products(product_id),
    store_id        INTEGER NOT NULL REFERENCES stores(store_id),
    return_date     TEXT NOT NULL,
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    refund_amount   REAL NOT NULL,
    reason          TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'Processed'
);

CREATE TABLE IF NOT EXISTS inventory (
    inventory_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id        INTEGER NOT NULL REFERENCES stores(store_id) ON DELETE CASCADE,
    product_id      INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    stock_qty       INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    reserved_qty    INTEGER NOT NULL DEFAULT 0 CHECK (reserved_qty >= 0),
    safety_stock    INTEGER NOT NULL DEFAULT 15 CHECK (safety_stock >= 0),
    reorder_point   INTEGER NOT NULL DEFAULT 25 CHECK (reorder_point >= 0),
    max_capacity    INTEGER NOT NULL DEFAULT 250 CHECK (max_capacity > 0),
    avg_daily_sales REAL NOT NULL DEFAULT 0,
    days_of_supply  REAL NOT NULL DEFAULT 0,
    stock_status    TEXT NOT NULL DEFAULT 'Healthy',
    last_restocked_at TEXT,
    updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (store_id, product_id)
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    po_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    po_number       TEXT NOT NULL UNIQUE,
    store_id        INTEGER NOT NULL REFERENCES stores(store_id),
    supplier_id     INTEGER NOT NULL REFERENCES suppliers(supplier_id),
    order_date      TEXT NOT NULL,
    expected_date   TEXT NOT NULL,
    received_date   TEXT,
    total_amount    REAL NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'Draft',
    approved_by     INTEGER REFERENCES users(user_id),
    notes           TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS purchase_order_items (
    po_item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    po_id           INTEGER NOT NULL REFERENCES purchase_orders(po_id) ON DELETE CASCADE,
    product_id      INTEGER NOT NULL REFERENCES products(product_id),
    ordered_qty     INTEGER NOT NULL CHECK (ordered_qty > 0),
    unit_cost       REAL NOT NULL CHECK (unit_cost > 0),
    line_total      REAL NOT NULL,
    received_qty    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS demand_forecasts (
    forecast_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER REFERENCES products(product_id) ON DELETE CASCADE,
    category_id     INTEGER REFERENCES categories(category_id) ON DELETE CASCADE,
    store_id        INTEGER REFERENCES stores(store_id) ON DELETE CASCADE,
    forecast_date   TEXT NOT NULL,
    horizon_type    TEXT NOT NULL CHECK (horizon_type IN ('daily', 'weekly')),
    actual_qty      REAL,
    predicted_qty   REAL NOT NULL,
    lower_bound     REAL NOT NULL DEFAULT 0,
    upper_bound     REAL NOT NULL DEFAULT 0,
    predicted_revenue REAL NOT NULL DEFAULT 0,
    model_name      TEXT NOT NULL,
    model_version   TEXT NOT NULL DEFAULT 'v1.0',
    explanation     TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS customer_segments (
    customer_id     INTEGER PRIMARY KEY REFERENCES customers(customer_id) ON DELETE CASCADE,
    recency_days    INTEGER NOT NULL,
    frequency       INTEGER NOT NULL,
    monetary_value  REAL NOT NULL,
    r_score         INTEGER NOT NULL,
    f_score         INTEGER NOT NULL,
    m_score         INTEGER NOT NULL,
    rfm_segment     TEXT NOT NULL,
    cluster_id      INTEGER NOT NULL,
    cluster_label   TEXT NOT NULL,
    churn_prob      REAL NOT NULL,
    churn_risk      TEXT NOT NULL,
    clv_estimate    REAL NOT NULL DEFAULT 0,
    ai_explanation  TEXT,
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS risk_alerts (
    alert_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_code      TEXT NOT NULL UNIQUE,
    risk_type       TEXT NOT NULL,
    severity        TEXT NOT NULL,
    risk_score      REAL NOT NULL,
    title           TEXT NOT NULL,
    product_id      INTEGER REFERENCES products(product_id),
    store_id        INTEGER REFERENCES stores(store_id),
    category_id     INTEGER REFERENCES categories(category_id),
    detection_method TEXT NOT NULL DEFAULT 'Isolation Forest + Rules',
    explanation     TEXT NOT NULL,
    suggested_action TEXT NOT NULL,
    metric_value    REAL,
    baseline_value  REAL,
    status          TEXT NOT NULL DEFAULT 'Open',
    detected_at     TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at     TEXT
);

CREATE TABLE IF NOT EXISTS recommendations (
    rec_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    rec_code        TEXT NOT NULL UNIQUE,
    rec_type        TEXT NOT NULL,
    priority        TEXT NOT NULL,
    title           TEXT NOT NULL,
    action_text     TEXT NOT NULL,
    reason          TEXT NOT NULL,
    supporting_metrics TEXT,
    expected_impact REAL NOT NULL DEFAULT 0,
    impact_label    TEXT NOT NULL,
    confidence_score REAL NOT NULL DEFAULT 85.0,
    product_id      INTEGER REFERENCES products(product_id),
    store_id        INTEGER REFERENCES stores(store_id),
    linked_alert_id INTEGER REFERENCES risk_alerts(alert_id),
    suggested_qty   INTEGER,
    suggested_price REAL,
    status          TEXT NOT NULL DEFAULT 'Pending',
    reviewed_by     INTEGER REFERENCES users(user_id),
    reviewed_at     TEXT,
    actual_outcome_impact REAL,
    evaluation_notes TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS product_associations (
    assoc_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    antecedent_id   INTEGER NOT NULL REFERENCES products(product_id),
    consequent_id   INTEGER NOT NULL REFERENCES products(product_id),
    support         REAL NOT NULL,
    confidence      REAL NOT NULL,
    lift            REAL NOT NULL,
    co_occurrence   INTEGER NOT NULL,
    bundle_discount REAL NOT NULL DEFAULT 8.0,
    est_bundle_lift_rev REAL NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (antecedent_id, consequent_id)
);

CREATE TABLE IF NOT EXISTS price_experiments (
    experiment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL REFERENCES products(product_id),
    current_price   REAL NOT NULL,
    proposed_price  REAL NOT NULL,
    discount_pct    REAL NOT NULL DEFAULT 0,
    est_demand_change_pct REAL NOT NULL,
    est_revenue_delta REAL NOT NULL,
    est_profit_delta REAL NOT NULL,
    rationale       TEXT,
    status          TEXT NOT NULL DEFAULT 'Pending Approval',
    requested_by    INTEGER REFERENCES users(user_id),
    approved_by     INTEGER REFERENCES users(user_id),
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    reviewed_at     TEXT
);

CREATE TABLE IF NOT EXISTS ai_conversations (
    conv_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER REFERENCES users(user_id),
    question        TEXT NOT NULL,
    generated_sql   TEXT,
    engine_mode     TEXT NOT NULL DEFAULT 'local-semantic',
    explanation     TEXT,
    row_count       INTEGER DEFAULT 0,
    execution_ms    INTEGER DEFAULT 0,
    chart_type      TEXT,
    status          TEXT NOT NULL DEFAULT 'success',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS decision_loop_events (
    event_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    loop_key        TEXT NOT NULL,
    stage           TEXT NOT NULL,
    product_id      INTEGER REFERENCES products(product_id),
    store_id        INTEGER REFERENCES stores(store_id),
    rec_id          INTEGER REFERENCES recommendations(rec_id),
    summary         TEXT NOT NULL,
    metric_json     TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS model_registry (
    model_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    model_key       TEXT NOT NULL UNIQUE,
    model_name      TEXT NOT NULL,
    task_type       TEXT NOT NULL,
    algorithm       TEXT NOT NULL,
    version         TEXT NOT NULL,
    metrics_json    TEXT NOT NULL,
    feature_importance TEXT,
    artifact_path   TEXT,
    training_rows   INTEGER NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'Active',
    trained_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS notifications (
    notif_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    message         TEXT NOT NULL,
    category        TEXT NOT NULL DEFAULT 'alert',
    severity        TEXT NOT NULL DEFAULT 'info',
    is_read         INTEGER NOT NULL DEFAULT 0,
    link_route      TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS audit_logs (
    log_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name      TEXT NOT NULL,
    action          TEXT NOT NULL,
    record_id       TEXT,
    details         TEXT,
    actor_user_id   INTEGER REFERENCES users(user_id),
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_products_supplier ON products(supplier_id);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_store_date ON sales(store_id, sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_customer_date ON sales(customer_id, sale_date);
CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS idx_sale_items_product ON sale_items(product_id);
CREATE INDEX IF NOT EXISTS idx_returns_date ON returns(return_date);
CREATE INDEX IF NOT EXISTS idx_returns_product ON returns(product_id);
CREATE INDEX IF NOT EXISTS idx_inventory_status ON inventory(stock_status);
CREATE INDEX IF NOT EXISTS idx_inventory_product ON inventory(product_id);
CREATE INDEX IF NOT EXISTS idx_forecasts_date_horizon ON demand_forecasts(forecast_date, horizon_type);
CREATE INDEX IF NOT EXISTS idx_cust_seg_churn ON customer_segments(churn_risk, churn_prob);
CREATE INDEX IF NOT EXISTS idx_risk_alerts_status ON risk_alerts(status, severity);
CREATE INDEX IF NOT EXISTS idx_recs_status ON recommendations(status, priority);
CREATE INDEX IF NOT EXISTS idx_assoc_lift ON product_associations(lift);

-- Trigger: audit recommendation status transitions
CREATE TRIGGER IF NOT EXISTS trg_audit_rec_status
AFTER UPDATE OF status ON recommendations
WHEN NEW.status != OLD.status
BEGIN
    INSERT INTO audit_logs (table_name, action, record_id, details, actor_user_id)
    VALUES ('recommendations', 'STATUS_CHANGE', NEW.rec_code,
            'Changed from ' || OLD.status || ' to ' || NEW.status, NEW.reviewed_by);
END;

-- Analytical Views (CTEs & Window Functions)
CREATE VIEW IF NOT EXISTS vw_monthly_revenue AS
WITH monthly AS (
    SELECT
        substr(sale_date, 1, 7) AS month_key,
        SUM(total_amount) AS revenue,
        SUM(gross_profit) AS gross_profit,
        COUNT(*) AS orders,
        COUNT(DISTINCT customer_id) AS unique_customers,
        AVG(total_amount) AS avg_order_value
    FROM sales
    WHERE status != 'Cancelled'
    GROUP BY substr(sale_date, 1, 7)
)
SELECT
    month_key,
    ROUND(revenue, 2) AS revenue,
    ROUND(gross_profit, 2) AS gross_profit,
    orders,
    unique_customers,
    ROUND(avg_order_value, 2) AS avg_order_value,
    ROUND(CASE WHEN LAG(revenue) OVER (ORDER BY month_key) > 0
               THEN ((revenue - LAG(revenue) OVER (ORDER BY month_key))
                     / LAG(revenue) OVER (ORDER BY month_key)) * 100
               ELSE 0 END, 2) AS mom_growth_pct,
    ROUND(SUM(revenue) OVER (ORDER BY month_key ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS cumulative_revenue
FROM monthly;

CREATE VIEW IF NOT EXISTS vw_store_performance AS
WITH store_agg AS (
    SELECT
        st.store_id, st.store_code, st.store_name, st.city, st.region, st.store_type, st.monthly_target,
        COALESCE(SUM(s.total_amount), 0) AS revenue,
        COALESCE(SUM(s.gross_profit), 0) AS gross_profit,
        COUNT(s.sale_id) AS orders,
        COUNT(DISTINCT s.customer_id) AS customers
    FROM stores st
    LEFT JOIN sales s ON s.store_id = st.store_id AND s.status != 'Cancelled'
    GROUP BY st.store_id
)
SELECT
    store_id, store_code, store_name, city, region, store_type, monthly_target,
    ROUND(revenue, 2) AS revenue,
    ROUND(gross_profit, 2) AS gross_profit,
    ROUND(CASE WHEN revenue > 0 THEN (gross_profit / revenue) * 100 ELSE 0 END, 2) AS margin_pct,
    orders, customers,
    RANK() OVER (ORDER BY revenue DESC) AS revenue_rank
FROM store_agg;

CREATE VIEW IF NOT EXISTS vw_category_performance AS
SELECT
    c.category_id, c.category_name, c.department,
    COUNT(DISTINCT p.product_id) AS product_count,
    COALESCE(SUM(si.quantity), 0) AS units_sold,
    ROUND(COALESCE(SUM(si.line_total), 0), 2) AS revenue,
    ROUND(COALESCE(SUM(si.line_profit), 0), 2) AS gross_profit,
    ROUND(CASE WHEN SUM(si.line_total) > 0 THEN (SUM(si.line_profit) / SUM(si.line_total)) * 100 ELSE 0 END, 2) AS margin_pct
FROM categories c
LEFT JOIN products p ON p.category_id = c.category_id
LEFT JOIN sale_items si ON si.product_id = p.product_id
GROUP BY c.category_id;

CREATE VIEW IF NOT EXISTS vw_inventory_health AS
SELECT
    i.inventory_id, i.store_id, st.store_name, i.product_id, p.sku, p.product_name,
    c.category_name, sp.supplier_name, sp.lead_time_days,
    i.stock_qty, i.safety_stock, i.reorder_point, i.max_capacity,
    i.avg_daily_sales, i.days_of_supply, i.stock_status,
    ROUND(i.stock_qty * p.cost_price, 2) AS stock_value,
    MAX(p.reorder_qty, CAST(ROUND(i.avg_daily_sales * (sp.lead_time_days + 10) - i.stock_qty) AS INTEGER)) AS recommended_reorder_qty
FROM inventory i
JOIN stores st ON st.store_id = i.store_id
JOIN products p ON p.product_id = i.product_id
JOIN categories c ON c.category_id = p.category_id
JOIN suppliers sp ON sp.supplier_id = p.supplier_id;
