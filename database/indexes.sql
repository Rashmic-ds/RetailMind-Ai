-- ============================================================================
-- RetailMind AI — PostgreSQL Performance Indexes
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_products_supplier ON products(supplier_id);
CREATE INDEX IF NOT EXISTS idx_products_name_trgm ON products USING gin(product_name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_customers_region ON customers(region);
CREATE INDEX IF NOT EXISTS idx_customers_store ON customers(preferred_store_id);
CREATE INDEX IF NOT EXISTS idx_customers_tier ON customers(loyalty_tier);
CREATE INDEX IF NOT EXISTS idx_customers_name_trgm ON customers USING gin(full_name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_store_date ON sales(store_id, sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_customer_date ON sales(customer_id, sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_status ON sales(status);
CREATE INDEX IF NOT EXISTS idx_sales_completed_date ON sales(sale_date) WHERE status = 'Completed';

CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS idx_sale_items_product ON sale_items(product_id);
CREATE INDEX IF NOT EXISTS idx_sale_items_prod_sale ON sale_items(product_id, sale_id);

CREATE INDEX IF NOT EXISTS idx_returns_date ON returns(return_date);
CREATE INDEX IF NOT EXISTS idx_returns_product ON returns(product_id);
CREATE INDEX IF NOT EXISTS idx_returns_store ON returns(store_id);

CREATE INDEX IF NOT EXISTS idx_inventory_status ON inventory(stock_status);
CREATE INDEX IF NOT EXISTS idx_inventory_product ON inventory(product_id);
CREATE INDEX IF NOT EXISTS idx_inventory_low_critical ON inventory(stock_qty, reorder_point)
    WHERE stock_status IN ('Critical', 'Low');

CREATE INDEX IF NOT EXISTS idx_forecasts_date_horizon ON demand_forecasts(forecast_date, horizon_type);
CREATE INDEX IF NOT EXISTS idx_forecasts_product ON demand_forecasts(product_id);
CREATE INDEX IF NOT EXISTS idx_forecasts_store ON demand_forecasts(store_id);

CREATE INDEX IF NOT EXISTS idx_cust_seg_cluster ON customer_segments(cluster_id);
CREATE INDEX IF NOT EXISTS idx_cust_seg_churn ON customer_segments(churn_risk, churn_prob DESC);

CREATE INDEX IF NOT EXISTS idx_risk_alerts_status_sev ON risk_alerts(status, severity);
CREATE INDEX IF NOT EXISTS idx_risk_alerts_type ON risk_alerts(risk_type);

CREATE INDEX IF NOT EXISTS idx_recommendations_status_pri ON recommendations(status, priority);
CREATE INDEX IF NOT EXISTS idx_product_assoc_lift ON product_associations(lift DESC);
CREATE INDEX IF NOT EXISTS idx_decision_loop_key ON decision_loop_events(loop_key, stage);
