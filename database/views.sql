-- ============================================================================
-- RetailMind AI — Analytical PostgreSQL Views (CTEs & Window Functions)
-- ============================================================================

-- Monthly revenue, profit, MoM growth using LAG() window function
CREATE OR REPLACE VIEW vw_monthly_revenue AS
WITH monthly AS (
    SELECT
        TO_CHAR(sale_date, 'YYYY-MM') AS month_key,
        SUM(total_amount) AS revenue,
        SUM(gross_profit) AS gross_profit,
        COUNT(*) AS orders,
        COUNT(DISTINCT customer_id) AS unique_customers,
        AVG(total_amount) AS avg_order_value
    FROM sales
    WHERE status <> 'Cancelled'
    GROUP BY TO_CHAR(sale_date, 'YYYY-MM')
)
SELECT
    month_key,
    ROUND(revenue, 2) AS revenue,
    ROUND(gross_profit, 2) AS gross_profit,
    orders,
    unique_customers,
    ROUND(avg_order_value, 2) AS avg_order_value,
    ROUND(
        CASE WHEN LAG(revenue) OVER (ORDER BY month_key) > 0
             THEN ((revenue - LAG(revenue) OVER (ORDER BY month_key))
                   / LAG(revenue) OVER (ORDER BY month_key)) * 100
             ELSE 0 END, 2
    ) AS mom_growth_pct,
    ROUND(SUM(revenue) OVER (ORDER BY month_key ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS cumulative_revenue
FROM monthly
ORDER BY month_key;

-- Store performance leaderboard using RANK() window function
CREATE OR REPLACE VIEW vw_store_performance AS
WITH store_agg AS (
    SELECT
        st.store_id,
        st.store_code,
        st.store_name,
        st.city,
        st.region,
        st.store_type,
        st.monthly_target,
        COALESCE(SUM(s.total_amount), 0) AS revenue,
        COALESCE(SUM(s.gross_profit), 0) AS gross_profit,
        COUNT(s.sale_id) AS orders,
        COUNT(DISTINCT s.customer_id) AS customers
    FROM stores st
    LEFT JOIN sales s ON s.store_id = st.store_id AND s.status <> 'Cancelled'
    GROUP BY st.store_id, st.store_code, st.store_name, st.city, st.region, st.store_type, st.monthly_target
)
SELECT
    store_id, store_code, store_name, city, region, store_type, monthly_target,
    ROUND(revenue, 2) AS revenue,
    ROUND(gross_profit, 2) AS gross_profit,
    ROUND(CASE WHEN revenue > 0 THEN (gross_profit / revenue) * 100 ELSE 0 END, 2) AS margin_pct,
    orders,
    customers,
    RANK() OVER (ORDER BY revenue DESC) AS revenue_rank,
    ROUND(CASE WHEN revenue > 0 THEN revenue / NULLIF(SUM(revenue) OVER (), 0) * 100 ELSE 0 END, 2) AS revenue_share_pct
FROM store_agg;

-- Category performance with revenue share
CREATE OR REPLACE VIEW vw_category_performance AS
SELECT
    c.category_id,
    c.category_name,
    c.department,
    COUNT(DISTINCT p.product_id) AS product_count,
    COALESCE(SUM(si.quantity), 0) AS units_sold,
    ROUND(COALESCE(SUM(si.line_total), 0), 2) AS revenue,
    ROUND(COALESCE(SUM(si.line_profit), 0), 2) AS gross_profit,
    ROUND(CASE WHEN SUM(si.line_total) > 0
               THEN (SUM(si.line_profit) / SUM(si.line_total)) * 100 ELSE 0 END, 2) AS margin_pct
FROM categories c
LEFT JOIN products p ON p.category_id = c.category_id
LEFT JOIN sale_items si ON si.product_id = p.product_id
GROUP BY c.category_id, c.category_name, c.department
ORDER BY revenue DESC;

-- Inventory Health View
CREATE OR REPLACE VIEW vw_inventory_health AS
SELECT
    i.inventory_id,
    i.store_id,
    st.store_name,
    i.product_id,
    p.sku,
    p.product_name,
    c.category_name,
    sp.supplier_name,
    sp.lead_time_days,
    i.stock_qty,
    i.safety_stock,
    i.reorder_point,
    i.max_capacity,
    i.avg_daily_sales,
    i.days_of_supply,
    i.stock_status,
    ROUND(i.stock_qty * p.cost_price, 2) AS stock_value,
    GREATEST(p.reorder_qty, CEIL(i.avg_daily_sales * (sp.lead_time_days + 10) - i.stock_qty)::INTEGER) AS recommended_reorder_qty
FROM inventory i
JOIN stores st ON st.store_id = i.store_id
JOIN products p ON p.product_id = i.product_id
JOIN categories c ON c.category_id = p.category_id
JOIN suppliers sp ON sp.supplier_id = p.supplier_id;

-- Top Products Ranked by Revenue & Margin
CREATE OR REPLACE VIEW vw_top_products AS
SELECT
    p.product_id,
    p.sku,
    p.product_name,
    p.brand,
    c.category_name,
    p.unit_price,
    p.cost_price,
    COALESCE(SUM(si.quantity), 0) AS units_sold,
    ROUND(COALESCE(SUM(si.line_total), 0), 2) AS revenue,
    ROUND(COALESCE(SUM(si.line_profit), 0), 2) AS gross_profit,
    RANK() OVER (ORDER BY COALESCE(SUM(si.line_total), 0) DESC) AS revenue_rank
FROM products p
JOIN categories c ON c.category_id = p.category_id
LEFT JOIN sale_items si ON si.product_id = p.product_id
GROUP BY p.product_id, p.sku, p.product_name, p.brand, c.category_name, p.unit_price, p.cost_price;

-- Customer Intelligence Summary View
CREATE OR REPLACE VIEW vw_customer_intelligence AS
SELECT
    cu.customer_id,
    cu.customer_code,
    cu.full_name,
    cu.city,
    cu.region,
    cu.loyalty_tier,
    cs.recency_days,
    cs.frequency,
    cs.monetary_value,
    cs.rfm_segment,
    cs.cluster_label,
    cs.churn_prob,
    cs.churn_risk,
    cs.clv_estimate,
    cs.ai_explanation
FROM customers cu
JOIN customer_segments cs ON cs.customer_id = cu.customer_id;
