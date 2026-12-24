-- ============================================================================
-- RetailMind AI — Least-Privilege Read-Only Role for AI SQL Assistant
-- Run as a PostgreSQL superuser after creating schema.sql & views.sql
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'retailmind_readonly') THEN
        CREATE ROLE retailmind_readonly LOGIN PASSWORD 'ChangeMe_ReadOnly_2026!';
    END IF;
END
$$;

GRANT CONNECT ON DATABASE retailmind_ai TO retailmind_readonly;
GRANT USAGE ON SCHEMA public TO retailmind_readonly;

-- Strictly SELECT-only on analytical tables & views (NO users or audit_logs access)
GRANT SELECT ON
    stores, categories, products, suppliers, customers,
    sales, sale_items, returns, inventory, purchase_orders,
    purchase_order_items, demand_forecasts, customer_segments,
    risk_alerts, recommendations, product_associations,
    vw_monthly_revenue, vw_store_performance, vw_category_performance,
    vw_inventory_health, vw_top_products, vw_customer_intelligence
TO retailmind_readonly;

-- Enforce statement timeout on the read-only role
ALTER ROLE retailmind_readonly SET statement_timeout = '5s';
ALTER ROLE retailmind_readonly SET default_transaction_read_only = on;
