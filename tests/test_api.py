"""RetailMind AI — Automated Backend API, Security & Integration Test Suite."""
from __future__ import annotations

import pytest
from app import create_app
from backend.sql_guard import SQLValidationError, sanitize_and_validate_sql


@pytest.fixture(scope="module")
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


@pytest.fixture(scope="module")
def admin_headers(client):
    r = client.post("/api/auth/login", json={"email": "admin@retailmind.ai", "password": "Admin@123"})
    assert r.status_code == 200, r.get_data(as_text=True)
    token = r.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.get_json()
    assert data["status"] == "ok"
    assert data["app"] == "RetailMind AI"
    assert "database" in data


def test_auth_protection_and_login(client):
    assert client.get("/api/dashboard/overview").status_code == 401
    bad = client.post("/api/auth/login", json={"email": "admin@retailmind.ai", "password": "wrong"})
    assert bad.status_code == 401
    ok = client.post("/api/auth/login", json={"email": "manager@retailmind.ai", "password": "Manager@123"})
    assert ok.status_code == 200
    assert ok.get_json()["user"]["role"] == "manager"


def test_dashboard_overview_real_data(client, admin_headers):
    r = client.get("/api/dashboard/overview", headers=admin_headers)
    assert r.status_code == 200
    data = r.get_json()
    assert data["kpis"]["total_customers"] == 20000
    assert data["kpis"]["total_products"] == 5000
    assert data["kpis"]["total_orders"] > 95000
    assert data["kpis"]["total_revenue"] > 0
    assert len(data["charts"]["monthly_revenue"]) >= 12
    assert len(data["decision_loop"]) >= 4


def test_all_module_endpoints(client, admin_headers):
    for url in [
        "/api/sales/summary",
        "/api/forecasting/overview?horizon=daily",
        "/api/forecasting/overview?horizon=weekly",
        "/api/inventory/overview",
        "/api/customers/overview",
        "/api/pricing/overview",
        "/api/discovery/overview",
        "/api/risk/overview",
        "/api/assistant/meta",
        "/api/recommendations/overview",
        "/api/reports/catalog",
        "/api/settings/status",
    ]:
        r = client.get(url, headers=admin_headers)
        assert r.status_code == 200, f"{url} returned {r.status_code}: {r.get_data(as_text=True)}"


def test_customer_history_and_search(client, admin_headers):
    r = client.get("/api/customers/1/history", headers=admin_headers)
    assert r.status_code == 200
    assert "orders" in r.get_json()
    sr = client.get("/api/dashboard/search?q=RetailMind", headers=admin_headers)
    assert sr.status_code == 200
    assert len(sr.get_json()["stores"]) > 0


def test_ai_assistant_live_query(client, admin_headers):
    r = client.post(
        "/api/assistant/ask",
        headers=admin_headers,
        json={"question": "Which products generated the highest revenue?"},
    )
    assert r.status_code == 200
    d = r.get_json()
    assert d["row_count"] > 0
    assert d["sql"].upper().startswith("SELECT")
    assert "LIMIT" in d["sql"].upper()


def test_sql_guard_blocks_dangerous_queries():
    bad_queries = [
        "DROP TABLE sales;",
        "DELETE FROM products WHERE 1=1",
        "SELECT * FROM users",
        "SELECT * FROM audit_logs",
        "SELECT 1; SELECT 2",
        "SELECT * FROM sales -- comment",
        "INSERT INTO stores (store_code) VALUES ('X')",
    ]
    for q in bad_queries:
        with pytest.raises(SQLValidationError):
            sanitize_and_validate_sql(q)

    good = sanitize_and_validate_sql("SELECT product_name, unit_price FROM products ORDER BY unit_price DESC")
    assert "LIMIT 200" in good


def test_simulator_and_pricing_simulation(client, admin_headers):
    r = client.post(
        "/api/simulator/run",
        headers=admin_headers,
        json={"demand_change_pct": 25, "discount_pct": 10, "price_change_pct": 0, "inventory_change_pct": 15, "supplier_delay_days": 3},
    )
    assert r.status_code == 200
    d = r.get_json()
    assert d["isolated_simulation"] is True
    assert d["simulated"]["monthly_revenue"] > 0

    pr = client.post("/api/pricing/simulate", headers=admin_headers, json={"product_id": 1, "discount_pct": 10})
    assert pr.status_code == 200
    assert pr.get_json()["proposed_price"] < pr.get_json()["current_price"]


def test_pdf_reports_generate_valid_pdf(client, admin_headers):
    for rt in ["sales", "inventory", "customers", "forecasts", "risks"]:
        r = client.get(f"/api/reports/download/{rt}", headers=admin_headers)
        assert r.status_code == 200, f"PDF {rt} failed"
        assert r.content_type == "application/pdf"
        assert r.data[:4] == b"%PDF"


def test_settings_table_counts_exact(client, admin_headers):
    r = client.get("/api/settings/status", headers=admin_headers)
    counts = r.get_json()["table_counts"]
    assert counts["customers"] == 20000
    assert counts["products"] == 5000
    assert counts["sales"] == 100000
    assert counts["sale_items"] == 200000
    assert counts["demand_forecasts"] > 5000
    assert counts["customer_segments"] == 20000
    assert counts["risk_alerts"] > 20
    assert counts["product_associations"] >= 10
