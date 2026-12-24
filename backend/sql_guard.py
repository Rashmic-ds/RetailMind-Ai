"""
Strict Read-Only SQL Validator for RetailMind AI Assistant.

Blocks every destructive/DDL/DML keyword, multi-statement injection, comments,
system catalogs, and sensitive auth tables before executing any query.
"""
from __future__ import annotations

import re
from backend.config import Config

ALLOWED_TABLES = {
    "stores", "categories", "products", "suppliers", "customers",
    "sales", "sale_items", "returns", "inventory", "purchase_orders",
    "purchase_order_items", "demand_forecasts", "customer_segments",
    "risk_alerts", "recommendations", "product_associations",
    "price_experiments", "vw_monthly_revenue", "vw_store_performance",
    "vw_category_performance", "vw_inventory_health", "vw_top_products",
    "vw_customer_intelligence",
}

FORBIDDEN_TABLES = {
    "users", "audit_logs", "sqlite_master", "sqlite_schema",
    "pg_shadow", "pg_authid", "pg_roles", "pg_user", "information_schema",
}

FORBIDDEN_KEYWORDS = re.compile(
    r"\b("
    r"INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|REPLACE|GRANT|REVOKE|"
    r"EXEC|EXECUTE|CALL|MERGE|COPY|VACUUM|ANALYZE|REINDEX|ATTACH|DETACH|"
    r"PRAGMA|SET|RESET|LOCK|UNLOCK|COMMENT|INTO\s+OUTFILE|LOAD_FILE|PG_SLEEP"
    r")\b",
    re.IGNORECASE,
)


class SQLValidationError(ValueError):
    pass


def sanitize_and_validate_sql(raw_sql: str) -> str:
    """Validate SQL is a single read-only SELECT/WITH query over allowed tables."""
    if not raw_sql or not raw_sql.strip():
        raise SQLValidationError("Empty SQL query rejected.")

    sql = raw_sql.strip()
    # Strip markdown code fences if an LLM returned them
    sql = re.sub(r"^```(?:sql)?\s*", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\s*```$", "", sql)
    sql = sql.strip()

    # Remove single trailing semicolon only
    if sql.endswith(";"):
        sql = sql[:-1].strip()

    # Reject multi-statements
    if ";" in sql:
        raise SQLValidationError("Multiple SQL statements are not allowed.")

    # Reject SQL comments (prevents obfuscated injection)
    if "--" in sql or "/*" in sql or "*/" in sql:
        raise SQLValidationError("SQL comments are not permitted.")

    # Must begin with SELECT or WITH
    if not re.match(r"^(SELECT|WITH)\b", sql, re.IGNORECASE):
        raise SQLValidationError("Only read-only SELECT or WITH queries are allowed.")

    # Reject forbidden keywords
    match = FORBIDDEN_KEYWORDS.search(sql)
    if match:
        raise SQLValidationError(f"Disallowed SQL keyword detected: {match.group(1).upper()}")

    # Reject forbidden system/auth tables
    lowered = sql.lower()
    for bad in FORBIDDEN_TABLES:
        if re.search(rf"\b{re.escape(bad)}\b", lowered):
            raise SQLValidationError(f"Access to restricted table '{bad}' is blocked.")

    # Extract CTE aliases so they are not flagged as unknown tables
    cte_names = {
        m.group(1).lower()
        for m in re.finditer(r"(?:\bWITH|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s+AS\s*\(", sql, re.IGNORECASE)
    }

    # Check FROM / JOIN references
    referenced = {
        m.group(1).lower()
        for m in re.finditer(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)", sql, re.IGNORECASE)
    }
    for tbl in referenced:
        if tbl in cte_names or tbl in {"select", "lateral"}:
            continue
        if tbl not in ALLOWED_TABLES:
            raise SQLValidationError(
                f"Table or view '{tbl}' is not in the approved retail analytics allowlist."
            )

    # Enforce LIMIT cap
    limit_cap = int(Config.AI_SQL_MAX_ROWS)
    lim_match = re.search(r"\bLIMIT\s+(\d+)\b", sql, re.IGNORECASE)
    if lim_match:
        requested = int(lim_match.group(1))
        if requested > limit_cap:
            sql = re.sub(r"\bLIMIT\s+\d+\b", f"LIMIT {limit_cap}", sql, count=1, flags=re.IGNORECASE)
    else:
        sql = f"{sql} LIMIT {limit_cap}"

    return sql
