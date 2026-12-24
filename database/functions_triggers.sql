-- ============================================================================
-- RetailMind AI — PL/pgSQL Functions, Stored Procedures & Triggers
-- ============================================================================

-- 1. Function to classify inventory stock status
CREATE OR REPLACE FUNCTION fn_compute_stock_status(
    p_stock_qty INTEGER,
    p_reorder_point INTEGER,
    p_safety_stock INTEGER,
    p_max_capacity INTEGER
) RETURNS VARCHAR AS $$
BEGIN
    IF p_stock_qty <= GREATEST(p_safety_stock / 2, 5) THEN
        RETURN 'Critical';
    ELSIF p_stock_qty <= p_reorder_point THEN
        RETURN 'Low';
    ELSIF p_stock_qty >= p_max_capacity * 0.90 THEN
        RETURN 'Overstock';
    ELSE
        RETURN 'Healthy';
    END IF;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- 2. Trigger function to keep inventory status & days_of_supply synchronized
CREATE OR REPLACE FUNCTION trg_update_inventory_status()
RETURNS TRIGGER AS $$
BEGIN
    NEW.stock_status := fn_compute_stock_status(
        NEW.stock_qty, NEW.reorder_point, NEW.safety_stock, NEW.max_capacity
    );
    NEW.days_of_supply := CASE
        WHEN NEW.avg_daily_sales > 0 THEN ROUND(NEW.stock_qty / NEW.avg_daily_sales, 2)
        ELSE 999.00
    END;
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS before_inventory_upsert ON inventory;
CREATE TRIGGER before_inventory_upsert
BEFORE INSERT OR UPDATE ON inventory
FOR EACH ROW EXECUTE FUNCTION trg_update_inventory_status();

-- 3. Trigger function to audit critical status transitions on recommendations
CREATE OR REPLACE FUNCTION trg_audit_recommendation_change()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status IS DISTINCT FROM OLD.status THEN
        INSERT INTO audit_logs (table_name, action, record_id, details, actor_user_id)
        VALUES (
            'recommendations',
            'STATUS_CHANGE',
            NEW.rec_code,
            format('Changed from %s to %s', OLD.status, NEW.status),
            NEW.reviewed_by
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS after_recommendation_update ON recommendations;
CREATE TRIGGER after_recommendation_update
AFTER UPDATE ON recommendations
FOR EACH ROW EXECUTE FUNCTION trg_audit_recommendation_change();

-- 4. Stored Function: Compute overall Inventory Health Score (0-100)
CREATE OR REPLACE FUNCTION fn_inventory_health_score()
RETURNS NUMERIC AS $$
DECLARE
    v_total NUMERIC;
    v_healthy NUMERIC;
    v_low NUMERIC;
    v_critical NUMERIC;
    v_overstock NUMERIC;
BEGIN
    SELECT COUNT(*),
           COUNT(*) FILTER (WHERE stock_status = 'Healthy'),
           COUNT(*) FILTER (WHERE stock_status = 'Low'),
           COUNT(*) FILTER (WHERE stock_status = 'Critical'),
           COUNT(*) FILTER (WHERE stock_status = 'Overstock')
    INTO v_total, v_healthy, v_low, v_critical, v_overstock
    FROM inventory;

    IF v_total = 0 THEN RETURN 100; END IF;
    RETURN ROUND(((v_healthy * 1.0 + v_overstock * 0.72 + v_low * 0.45 + v_critical * 0.10) / v_total) * 100, 1);
END;
$$ LANGUAGE plpgsql STABLE;

-- 5. Stored Procedure: Transactional Purchase Order Approval & Restock
CREATE OR REPLACE PROCEDURE sp_approve_replenishment(
    p_po_id INTEGER,
    p_actor_id INTEGER
)
LANGUAGE plpgsql AS $$
DECLARE
    v_store_id INTEGER;
    v_item RECORD;
BEGIN
    SELECT store_id INTO v_store_id FROM purchase_orders WHERE po_id = p_po_id FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Purchase order % not found', p_po_id;
    END IF;

    UPDATE purchase_orders
    SET status = 'Approved', approved_by = p_actor_id
    WHERE po_id = p_po_id;

    FOR v_item IN SELECT product_id, ordered_qty FROM purchase_order_items WHERE po_id = p_po_id LOOP
        UPDATE inventory
        SET stock_qty = stock_qty + v_item.ordered_qty,
            last_restocked_at = NOW()
        WHERE store_id = v_store_id AND product_id = v_item.product_id;
    END LOOP;

    INSERT INTO audit_logs (table_name, action, record_id, details, actor_user_id)
    VALUES ('purchase_orders', 'APPROVED', p_po_id::TEXT, 'PO approved and stock replenished', p_actor_id);
END;
$$;
