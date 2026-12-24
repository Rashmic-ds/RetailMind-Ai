-- ============================================================================
-- RetailMind AI — Advanced PostgreSQL Relational Schema
-- AI-Powered Retail Demand Prediction, Inventory Optimization &
-- Customer Intelligence Platform
-- ============================================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- 1. USERS (Authentication & RBAC)
CREATE TABLE IF NOT EXISTS users (
    user_id         SERIAL PRIMARY KEY,
    full_name       VARCHAR(120) NOT NULL,
    email           VARCHAR(180) NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    role            VARCHAR(30) NOT NULL DEFAULT 'analyst'
                    CHECK (role IN ('admin', 'manager', 'analyst', 'viewer')),
    department      VARCHAR(80) DEFAULT 'Retail Intelligence',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. STORES
CREATE TABLE IF NOT EXISTS stores (
    store_id        SERIAL PRIMARY KEY,
    store_code      VARCHAR(20) NOT NULL UNIQUE,
    store_name      VARCHAR(120) NOT NULL,
    city            VARCHAR(80) NOT NULL,
    state           VARCHAR(80) NOT NULL,
    region          VARCHAR(40) NOT NULL
                    CHECK (region IN ('North', 'South', 'East', 'West', 'Central')),
    store_type      VARCHAR(40) NOT NULL
                    CHECK (store_type IN ('Flagship', 'Hypermarket', 'Express', 'Outlet')),
    area_sqft       INTEGER NOT NULL CHECK (area_sqft > 0),
    manager_name    VARCHAR(120),
    opened_date     DATE NOT NULL,
    monthly_target  NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (monthly_target >= 0),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. CATEGORIES (Hierarchical)
CREATE TABLE IF NOT EXISTS categories (
    category_id     SERIAL PRIMARY KEY,
    category_code   VARCHAR(20) NOT NULL UNIQUE,
    category_name   VARCHAR(100) NOT NULL UNIQUE,
    parent_id       INTEGER REFERENCES categories(category_id) ON DELETE SET NULL,
    department      VARCHAR(80) NOT NULL,
    target_margin   NUMERIC(5,2) NOT NULL DEFAULT 25.00
                    CHECK (target_margin >= 0 AND target_margin <= 95),
    description     TEXT
);

-- 4. SUPPLIERS
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id     SERIAL PRIMARY KEY,
    supplier_code   VARCHAR(20) NOT NULL UNIQUE,
    supplier_name   VARCHAR(150) NOT NULL,
    contact_email   VARCHAR(180),
    contact_phone   VARCHAR(40),
    city            VARCHAR(80),
    country         VARCHAR(80) NOT NULL DEFAULT 'India',
    lead_time_days  INTEGER NOT NULL CHECK (lead_time_days BETWEEN 1 AND 120),
    reliability_score NUMERIC(4,2) NOT NULL DEFAULT 0.90
                    CHECK (reliability_score BETWEEN 0 AND 1),
    payment_terms   VARCHAR(40) DEFAULT 'Net 30',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. PRODUCTS
CREATE TABLE IF NOT EXISTS products (
    product_id      SERIAL PRIMARY KEY,
    sku             VARCHAR(32) NOT NULL UNIQUE,
    product_name    VARCHAR(200) NOT NULL,
    brand           VARCHAR(100) NOT NULL,
    category_id     INTEGER NOT NULL REFERENCES categories(category_id) ON DELETE RESTRICT,
    supplier_id     INTEGER NOT NULL REFERENCES suppliers(supplier_id) ON DELETE RESTRICT,
    cost_price      NUMERIC(12,2) NOT NULL CHECK (cost_price > 0),
    unit_price      NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    mrp             NUMERIC(12,2) NOT NULL CHECK (mrp >= unit_price),
    tax_rate        NUMERIC(5,2) NOT NULL DEFAULT 18.00 CHECK (tax_rate BETWEEN 0 AND 50),
    seasonality     VARCHAR(30) NOT NULL DEFAULT 'All-Season'
                    CHECK (seasonality IN ('All-Season', 'Summer', 'Winter', 'Festive', 'Monsoon')),
    elasticity      NUMERIC(5,2) NOT NULL DEFAULT -1.20
                    CHECK (elasticity BETWEEN -5.0 AND 0.0),
    reorder_point   INTEGER NOT NULL DEFAULT 25 CHECK (reorder_point >= 0),
    reorder_qty     INTEGER NOT NULL DEFAULT 60 CHECK (reorder_qty > 0),
    image_color     VARCHAR(16) DEFAULT '#6366F1',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_margin_valid CHECK (unit_price >= cost_price * 0.85)
);

-- 6. CUSTOMERS
CREATE TABLE IF NOT EXISTS customers (
    customer_id     SERIAL PRIMARY KEY,
    customer_code   VARCHAR(24) NOT NULL UNIQUE,
    full_name       VARCHAR(150) NOT NULL,
    email           VARCHAR(180) UNIQUE,
    phone           VARCHAR(40),
    gender          VARCHAR(20) CHECK (gender IN ('Female', 'Male', 'Non-Binary', 'Prefer Not to Say')),
    age_group       VARCHAR(20) CHECK (age_group IN ('18-24', '25-34', '35-44', '45-54', '55+')),
    city            VARCHAR(80) NOT NULL,
    region          VARCHAR(40) NOT NULL,
    preferred_store_id INTEGER REFERENCES stores(store_id) ON DELETE SET NULL,
    loyalty_tier    VARCHAR(20) NOT NULL DEFAULT 'Bronze'
                    CHECK (loyalty_tier IN ('Bronze', 'Silver', 'Gold', 'Platinum')),
    signup_date     DATE NOT NULL,
    acquisition_channel VARCHAR(40) DEFAULT 'In-Store',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. SALES (Order Headers)
CREATE TABLE IF NOT EXISTS sales (
    sale_id         SERIAL PRIMARY KEY,
    invoice_number  VARCHAR(32) NOT NULL UNIQUE,
    store_id        INTEGER NOT NULL REFERENCES stores(store_id) ON DELETE RESTRICT,
    customer_id     INTEGER NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    sale_date       DATE NOT NULL,
    sale_timestamp  TIMESTAMPTZ NOT NULL,
    payment_method  VARCHAR(30) NOT NULL
                    CHECK (payment_method IN ('Card', 'UPI', 'Cash', 'Net Banking', 'Wallet')),
    channel         VARCHAR(30) NOT NULL DEFAULT 'In-Store'
                    CHECK (channel IN ('In-Store', 'Online', 'Click & Collect', 'Mobile App')),
    subtotal        NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (subtotal >= 0),
    discount_amount NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    tax_amount      NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (tax_amount >= 0),
    total_amount    NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
    total_cost      NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (total_cost >= 0),
    gross_profit    NUMERIC(14,2) NOT NULL DEFAULT 0,
    is_promo        BOOLEAN NOT NULL DEFAULT FALSE,
    status          VARCHAR(20) NOT NULL DEFAULT 'Completed'
                    CHECK (status IN ('Completed', 'Refunded', 'Partially Returned', 'Cancelled'))
);

-- 8. SALE_ITEMS (Order Lines)
CREATE TABLE IF NOT EXISTS sale_items (
    sale_item_id    SERIAL PRIMARY KEY,
    sale_id         INTEGER NOT NULL REFERENCES sales(sale_id) ON DELETE CASCADE,
    product_id      INTEGER NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    unit_price      NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    cost_price      NUMERIC(12,2) NOT NULL CHECK (cost_price > 0),
    discount_pct    NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (discount_pct BETWEEN 0 AND 80),
    line_total      NUMERIC(14,2) NOT NULL CHECK (line_total >= 0),
    line_profit     NUMERIC(14,2) NOT NULL
);

-- 9. RETURNS
CREATE TABLE IF NOT EXISTS returns (
    return_id       SERIAL PRIMARY KEY,
    sale_id         INTEGER NOT NULL REFERENCES sales(sale_id) ON DELETE CASCADE,
    sale_item_id    INTEGER NOT NULL REFERENCES sale_items(sale_item_id) ON DELETE CASCADE,
    product_id      INTEGER NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    store_id        INTEGER NOT NULL REFERENCES stores(store_id) ON DELETE RESTRICT,
    return_date     DATE NOT NULL,
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    refund_amount   NUMERIC(14,2) NOT NULL CHECK (refund_amount >= 0),
    reason          VARCHAR(80) NOT NULL
                    CHECK (reason IN ('Defective', 'Size/Fit Issue', 'Damaged in Transit',
                                      'Not as Described', 'Changed Mind', 'Late Delivery', 'Quality Issue')),
    status          VARCHAR(25) NOT NULL DEFAULT 'Processed'
                    CHECK (status IN ('Pending', 'Processed', 'Rejected'))
);

-- 10. INVENTORY (Current Stock per Store & Product)
CREATE TABLE IF NOT EXISTS inventory (
    inventory_id    SERIAL PRIMARY KEY,
    store_id        INTEGER NOT NULL REFERENCES stores(store_id) ON DELETE CASCADE,
    product_id      INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    stock_qty       INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    reserved_qty    INTEGER NOT NULL DEFAULT 0 CHECK (reserved_qty >= 0),
    safety_stock    INTEGER NOT NULL DEFAULT 15 CHECK (safety_stock >= 0),
    reorder_point   INTEGER NOT NULL DEFAULT 25 CHECK (reorder_point >= 0),
    max_capacity    INTEGER NOT NULL DEFAULT 250 CHECK (max_capacity > 0),
    avg_daily_sales NUMERIC(8,2) NOT NULL DEFAULT 0 CHECK (avg_daily_sales >= 0),
    days_of_supply  NUMERIC(8,2) NOT NULL DEFAULT 0 CHECK (days_of_supply >= 0),
    stock_status    VARCHAR(20) NOT NULL DEFAULT 'Healthy'
                    CHECK (stock_status IN ('Critical', 'Low', 'Healthy', 'Overstock')),
    last_restocked_at TIMESTAMPTZ,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (store_id, product_id)
);

-- 11. PURCHASE_ORDERS
CREATE TABLE IF NOT EXISTS purchase_orders (
    po_id           SERIAL PRIMARY KEY,
    po_number       VARCHAR(32) NOT NULL UNIQUE,
    store_id        INTEGER NOT NULL REFERENCES stores(store_id) ON DELETE RESTRICT,
    supplier_id     INTEGER NOT NULL REFERENCES suppliers(supplier_id) ON DELETE RESTRICT,
    order_date      DATE NOT NULL DEFAULT CURRENT_DATE,
    expected_date   DATE NOT NULL,
    received_date   DATE,
    total_amount    NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
    status          VARCHAR(25) NOT NULL DEFAULT 'Draft'
                    CHECK (status IN ('Draft', 'Pending Approval', 'Approved', 'Ordered', 'Received', 'Cancelled')),
    approved_by     INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    notes           TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 12. PURCHASE_ORDER_ITEMS
CREATE TABLE IF NOT EXISTS purchase_order_items (
    po_item_id      SERIAL PRIMARY KEY,
    po_id           INTEGER NOT NULL REFERENCES purchase_orders(po_id) ON DELETE CASCADE,
    product_id      INTEGER NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    ordered_qty     INTEGER NOT NULL CHECK (ordered_qty > 0),
    unit_cost       NUMERIC(12,2) NOT NULL CHECK (unit_cost > 0),
    line_total      NUMERIC(14,2) NOT NULL CHECK (line_total >= 0),
    received_qty    INTEGER NOT NULL DEFAULT 0 CHECK (received_qty >= 0)
);

-- 13. DEMAND_FORECASTS (ML Predictions persisted in DB)
CREATE TABLE IF NOT EXISTS demand_forecasts (
    forecast_id     SERIAL PRIMARY KEY,
    product_id      INTEGER REFERENCES products(product_id) ON DELETE CASCADE,
    category_id     INTEGER REFERENCES categories(category_id) ON DELETE CASCADE,
    store_id        INTEGER REFERENCES stores(store_id) ON DELETE CASCADE,
    forecast_date   DATE NOT NULL,
    horizon_type    VARCHAR(20) NOT NULL CHECK (horizon_type IN ('daily', 'weekly')),
    actual_qty      NUMERIC(12,2),
    predicted_qty   NUMERIC(12,2) NOT NULL CHECK (predicted_qty >= 0),
    lower_bound     NUMERIC(12,2) NOT NULL DEFAULT 0,
    upper_bound     NUMERIC(12,2) NOT NULL DEFAULT 0,
    predicted_revenue NUMERIC(14,2) NOT NULL DEFAULT 0,
    model_name      VARCHAR(60) NOT NULL,
    model_version   VARCHAR(20) NOT NULL DEFAULT 'v1.0',
    explanation     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 14. CUSTOMER_SEGMENTS (RFM + K-Means + Churn + CLV)
CREATE TABLE IF NOT EXISTS customer_segments (
    customer_id     INTEGER PRIMARY KEY REFERENCES customers(customer_id) ON DELETE CASCADE,
    recency_days    INTEGER NOT NULL CHECK (recency_days >= 0),
    frequency       INTEGER NOT NULL CHECK (frequency >= 0),
    monetary_value  NUMERIC(14,2) NOT NULL CHECK (monetary_value >= 0),
    r_score         INTEGER NOT NULL CHECK (r_score BETWEEN 1 AND 5),
    f_score         INTEGER NOT NULL CHECK (f_score BETWEEN 1 AND 5),
    m_score         INTEGER NOT NULL CHECK (m_score BETWEEN 1 AND 5),
    rfm_segment     VARCHAR(50) NOT NULL,
    cluster_id      INTEGER NOT NULL,
    cluster_label   VARCHAR(60) NOT NULL,
    churn_prob      NUMERIC(6,4) NOT NULL CHECK (churn_prob BETWEEN 0 AND 1),
    churn_risk      VARCHAR(20) NOT NULL CHECK (churn_risk IN ('Low', 'Medium', 'High', 'Critical')),
    clv_estimate    NUMERIC(14,2) NOT NULL DEFAULT 0,
    ai_explanation  TEXT,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 15. RISK_ALERTS (Retail Risk Radar + Isolation Forest Anomalies)
CREATE TABLE IF NOT EXISTS risk_alerts (
    alert_id        SERIAL PRIMARY KEY,
    alert_code      VARCHAR(32) NOT NULL UNIQUE,
    risk_type       VARCHAR(50) NOT NULL
                    CHECK (risk_type IN ('Sales Drop', 'Stock Shortage', 'Return Spike',
                                         'Unusual Transaction', 'Inventory Anomaly', 'Churn Surge')),
    severity        VARCHAR(20) NOT NULL CHECK (severity IN ('Low', 'Medium', 'High', 'Critical')),
    risk_score      NUMERIC(5,2) NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    title           VARCHAR(200) NOT NULL,
    product_id      INTEGER REFERENCES products(product_id) ON DELETE SET NULL,
    store_id        INTEGER REFERENCES stores(store_id) ON DELETE SET NULL,
    category_id     INTEGER REFERENCES categories(category_id) ON DELETE SET NULL,
    detection_method VARCHAR(50) NOT NULL DEFAULT 'Isolation Forest + Rules',
    explanation     TEXT NOT NULL,
    suggested_action TEXT NOT NULL,
    metric_value    NUMERIC(14,2),
    baseline_value  NUMERIC(14,2),
    status          VARCHAR(25) NOT NULL DEFAULT 'Open'
                    CHECK (status IN ('Open', 'Acknowledged', 'In Progress', 'Resolved', 'Dismissed')),
    detected_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);

-- 16. RECOMMENDATIONS (AI Recommendation Centre & Decision Loop)
CREATE TABLE IF NOT EXISTS recommendations (
    rec_id          SERIAL PRIMARY KEY,
    rec_code        VARCHAR(32) NOT NULL UNIQUE,
    rec_type        VARCHAR(40) NOT NULL
                    CHECK (rec_type IN ('Replenishment', 'Pricing', 'Bundle', 'Retention', 'Risk Mitigation', 'Markdown')),
    priority        VARCHAR(20) NOT NULL CHECK (priority IN ('Low', 'Medium', 'High', 'Critical')),
    title           VARCHAR(220) NOT NULL,
    action_text     TEXT NOT NULL,
    reason          TEXT NOT NULL,
    supporting_metrics JSONB,
    expected_impact NUMERIC(14,2) NOT NULL DEFAULT 0,
    impact_label    VARCHAR(80) NOT NULL,
    confidence_score NUMERIC(5,2) NOT NULL DEFAULT 85.0 CHECK (confidence_score BETWEEN 0 AND 100),
    product_id      INTEGER REFERENCES products(product_id) ON DELETE SET NULL,
    store_id        INTEGER REFERENCES stores(store_id) ON DELETE SET NULL,
    linked_alert_id INTEGER REFERENCES risk_alerts(alert_id) ON DELETE SET NULL,
    suggested_qty   INTEGER,
    suggested_price NUMERIC(12,2),
    status          VARCHAR(25) NOT NULL DEFAULT 'Pending'
                    CHECK (status IN ('Pending', 'Approved', 'Rejected', 'Completed')),
    reviewed_by     INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    reviewed_at     TIMESTAMPTZ,
    actual_outcome_impact NUMERIC(14,2),
    evaluation_notes TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 17. PRODUCT_ASSOCIATIONS (Market Basket Analysis — Apriori / FP-Growth)
CREATE TABLE IF NOT EXISTS product_associations (
    assoc_id        SERIAL PRIMARY KEY,
    antecedent_id   INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    consequent_id   INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    support         NUMERIC(8,5) NOT NULL CHECK (support >= 0 AND support <= 1),
    confidence      NUMERIC(8,5) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    lift            NUMERIC(8,4) NOT NULL CHECK (lift >= 0),
    co_occurrence   INTEGER NOT NULL CHECK (co_occurrence > 0),
    bundle_discount NUMERIC(5,2) NOT NULL DEFAULT 8.0,
    est_bundle_lift_rev NUMERIC(14,2) NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (antecedent_id, consequent_id)
);

-- 18. PRICE_EXPERIMENTS (Manager-approved pricing changes)
CREATE TABLE IF NOT EXISTS price_experiments (
    experiment_id   SERIAL PRIMARY KEY,
    product_id      INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    current_price   NUMERIC(12,2) NOT NULL,
    proposed_price  NUMERIC(12,2) NOT NULL,
    discount_pct    NUMERIC(5,2) NOT NULL DEFAULT 0,
    est_demand_change_pct NUMERIC(7,2) NOT NULL,
    est_revenue_delta NUMERIC(14,2) NOT NULL,
    est_profit_delta NUMERIC(14,2) NOT NULL,
    rationale       TEXT,
    status          VARCHAR(25) NOT NULL DEFAULT 'Pending Approval'
                    CHECK (status IN ('Pending Approval', 'Approved', 'Rejected', 'Applied')),
    requested_by    INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    approved_by     INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewed_at     TIMESTAMPTZ
);

-- 19. AI_CONVERSATIONS (RetailMind AI Assistant History)
CREATE TABLE IF NOT EXISTS ai_conversations (
    conv_id         SERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    question        TEXT NOT NULL,
    generated_sql   TEXT,
    engine_mode     VARCHAR(40) NOT NULL DEFAULT 'local-semantic',
    explanation     TEXT,
    row_count       INTEGER DEFAULT 0,
    execution_ms    INTEGER DEFAULT 0,
    chart_type      VARCHAR(30),
    status          VARCHAR(20) NOT NULL DEFAULT 'success',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 20. DECISION_LOOP_EVENTS (DETECT -> PREDICT -> EXPLAIN -> RECOMMEND -> EVALUATE)
CREATE TABLE IF NOT EXISTS decision_loop_events (
    event_id        SERIAL PRIMARY KEY,
    loop_key        VARCHAR(40) NOT NULL,
    stage           VARCHAR(20) NOT NULL
                    CHECK (stage IN ('DETECT', 'PREDICT', 'EXPLAIN', 'RECOMMEND', 'EVALUATE')),
    product_id      INTEGER REFERENCES products(product_id) ON DELETE SET NULL,
    store_id        INTEGER REFERENCES stores(store_id) ON DELETE SET NULL,
    rec_id          INTEGER REFERENCES recommendations(rec_id) ON DELETE SET NULL,
    summary         TEXT NOT NULL,
    metric_json     JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 21. MODEL_REGISTRY (ML Model Training History & Metrics)
CREATE TABLE IF NOT EXISTS model_registry (
    model_id        SERIAL PRIMARY KEY,
    model_key       VARCHAR(60) NOT NULL UNIQUE,
    model_name      VARCHAR(120) NOT NULL,
    task_type       VARCHAR(50) NOT NULL,
    algorithm       VARCHAR(80) NOT NULL,
    version         VARCHAR(20) NOT NULL,
    metrics_json    JSONB NOT NULL,
    feature_importance JSONB,
    artifact_path   TEXT,
    training_rows   INTEGER NOT NULL DEFAULT 0,
    status          VARCHAR(20) NOT NULL DEFAULT 'Active',
    trained_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 22. NOTIFICATIONS & AUDIT LOG
CREATE TABLE IF NOT EXISTS notifications (
    notif_id        SERIAL PRIMARY KEY,
    title           VARCHAR(160) NOT NULL,
    message         TEXT NOT NULL,
    category        VARCHAR(30) NOT NULL DEFAULT 'alert',
    severity        VARCHAR(20) NOT NULL DEFAULT 'info',
    is_read         BOOLEAN NOT NULL DEFAULT FALSE,
    link_route      VARCHAR(60),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    log_id          SERIAL PRIMARY KEY,
    table_name      VARCHAR(60) NOT NULL,
    action          VARCHAR(20) NOT NULL,
    record_id       VARCHAR(60),
    details         TEXT,
    actor_user_id   INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
