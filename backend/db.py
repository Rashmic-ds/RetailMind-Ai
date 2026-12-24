"""
Unified Database Adapter for RetailMind AI.

Primary engine: PostgreSQL (psycopg2 ThreadedConnectionPool) when DATABASE_URL is configured
and reachable.
Local mirror fallback: SQLite (database/retailmind_local.db) when PostgreSQL is unavailable
and ALLOW_SQLITE_FALLBACK=true — transparently reported via get_db_info().
"""
from __future__ import annotations

import logging
import os
import re
import sqlite3
import threading
import time
from contextlib import contextmanager
from decimal import Decimal
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

from backend.config import Config

logger = logging.getLogger("retailmind.db")

_pg_pool = None
_engine_lock = threading.Lock()
_active_engine: str | None = None
_fallback_reason: str | None = None
_sqlite_ro_warned = False


def _serialize_val(v: Any) -> Any:
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return v


def _row_to_dict(columns: list[str], row: Iterable[Any]) -> dict[str, Any]:
    return {col: _serialize_val(val) for col, val in zip(columns, row)}


def _adapt_sql_for_sqlite(sql: str) -> str:
    """Translate PostgreSQL-style %s placeholders and minor syntax for SQLite."""
    out = sql.replace("%s", "?")
    out = out.replace("ILIKE", "LIKE").replace("ilike", "LIKE")
    out = re.sub(r"::(?:INTEGER|INT|NUMERIC|FLOAT|TEXT|DATE)", "", out, flags=re.IGNORECASE)
    return out


def init_engine(force: bool = False) -> str:
    """Detect and initialize PostgreSQL pool or transparent SQLite mirror."""
    global _pg_pool, _active_engine, _fallback_reason
    with _engine_lock:
        if _active_engine and not force:
            return _active_engine

        if Config.DATABASE_URL:
            try:
                import psycopg2
                from psycopg2 import pool

                _pg_pool = pool.ThreadedConnectionPool(
                    minconn=1,
                    maxconn=12,
                    dsn=Config.DATABASE_URL,
                    connect_timeout=3,
                )
                conn = _pg_pool.getconn()
                try:
                    with conn.cursor() as cur:
                        cur.execute("SELECT 1")
                finally:
                    _pg_pool.putconn(conn)
                _active_engine = "postgresql"
                _fallback_reason = None
                logger.info("Connected to PostgreSQL primary database.")
                return _active_engine
            except Exception as exc:
                _pg_pool = None
                _fallback_reason = f"PostgreSQL unreachable ({exc.__class__.__name__}: {exc})"
                logger.warning(_fallback_reason)
                if not Config.ALLOW_SQLITE_FALLBACK:
                    raise RuntimeError(_fallback_reason) from exc
        else:
            _fallback_reason = "DATABASE_URL is not configured; using SQLite local mirror."

        sqlite_target = Path(Config.SQLITE_PATH)
        if os.getenv("VERCEL") and not Config.DATABASE_URL:
            tmp_db = Path("/tmp/retailmind_local.db")
            if not tmp_db.exists() and sqlite_target.exists():
                import shutil
                shutil.copy2(sqlite_target, tmp_db)
            Config.SQLITE_PATH = str(tmp_db)
        else:
            sqlite_target.parent.mkdir(parents=True, exist_ok=True)
        _active_engine = "sqlite"
        logger.info("Active database engine: sqlite (%s)", Config.SQLITE_PATH)
        return _active_engine


def get_engine() -> str:
    return _active_engine or init_engine()


def get_db_info() -> dict[str, Any]:
    eng = get_engine()
    return {
        "engine": eng,
        "engine_label": "PostgreSQL" if eng == "postgresql" else "SQLite Local Mirror",
        "is_postgresql": eng == "postgresql",
        "readonly_url_configured": bool(Config.READONLY_DATABASE_URL),
        "fallback_reason": _fallback_reason,
        "sqlite_path": Config.SQLITE_PATH if eng == "sqlite" else None,
        "schema_scripts": [
            "database/schema.sql",
            "database/indexes.sql",
            "database/views.sql",
            "database/functions_triggers.sql",
            "database/readonly_role.sql",
        ],
    }


def _open_sqlite_conn(readonly: bool = False) -> sqlite3.Connection:
    if readonly:
        uri = f"file:{Path(Config.SQLITE_PATH).as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=Config.AI_SQL_TIMEOUT_MS / 1000.0)
    else:
        conn = sqlite3.connect(Config.SQLITE_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA cache_size = -64000")
    conn.execute("PRAGMA temp_store = MEMORY")
    return conn


@contextmanager
def get_connection(readonly: bool = False):
    eng = get_engine()
    if eng == "postgresql":
        import psycopg2

        if readonly and Config.READONLY_DATABASE_URL:
            conn = psycopg2.connect(Config.READONLY_DATABASE_URL, connect_timeout=3)
            try:
                with conn.cursor() as cur:
                    cur.execute(f"SET statement_timeout = {int(Config.AI_SQL_TIMEOUT_MS)}")
                yield conn
            finally:
                conn.close()
            return

        conn = _pg_pool.getconn()
        try:
            if readonly:
                conn.set_session(readonly=True, autocommit=True)
                with conn.cursor() as cur:
                    cur.execute(f"SET statement_timeout = {int(Config.AI_SQL_TIMEOUT_MS)}")
            yield conn
            if not readonly:
                conn.commit()
        except Exception:
            if not readonly:
                conn.rollback()
            raise
        finally:
            if readonly:
                try:
                    conn.set_session(readonly=False, autocommit=False)
                except Exception:
                    pass
            _pg_pool.putconn(conn)
    else:
        conn = _open_sqlite_conn(readonly=readonly)
        if readonly:
            # Enforce query deadline with SQLite progress handler
            deadline = time.monotonic() + (Config.AI_SQL_TIMEOUT_MS / 1000.0)

            def _check_timeout():
                return 1 if time.monotonic() > deadline else 0

            conn.set_progress_handler(_check_timeout, 10000)
        try:
            yield conn
            if not readonly:
                conn.commit()
        except Exception:
            if not readonly:
                conn.rollback()
            raise
        finally:
            conn.close()


def query_all(sql: str, params: tuple | list = (), readonly: bool = False) -> list[dict[str, Any]]:
    eng = get_engine()
    with get_connection(readonly=readonly) as conn:
        if eng == "postgresql":
            with conn.cursor() as cur:
                cur.execute(sql, params)
                cols = [d[0] for d in cur.description] if cur.description else []
                return [_row_to_dict(cols, r) for r in cur.fetchall()]
        else:
            sql_local = _adapt_sql_for_sqlite(sql)
            cur = conn.execute(sql_local, params)
            rows = cur.fetchall()
            if not cur.description:
                return []
            cols = [d[0] for d in cur.description]
            return [_row_to_dict(cols, tuple(r)) for r in rows]


def query_one(sql: str, params: tuple | list = (), readonly: bool = False) -> dict[str, Any] | None:
    rows = query_all(sql, params, readonly=readonly)
    return rows[0] if rows else None


def execute(sql: str, params: tuple | list = (), returning_id: bool = False) -> int:
    eng = get_engine()
    with get_connection(readonly=False) as conn:
        if eng == "postgresql":
            with conn.cursor() as cur:
                cur.execute(sql, params)
                if returning_id:
                    row = cur.fetchone()
                    return int(row[0]) if row else 0
                return cur.rowcount
        else:
            sql_local = _adapt_sql_for_sqlite(sql)
            if returning_id:
                sql_local = re.sub(r"\s+RETURNING\s+\w+\s*$", "", sql_local, flags=re.IGNORECASE)
            cur = conn.execute(sql_local, params)
            if returning_id:
                return int(cur.lastrowid or 0)
            return cur.rowcount


def execute_many(sql: str, rows: Iterable[tuple | list]) -> int:
    eng = get_engine()
    with get_connection(readonly=False) as conn:
        if eng == "postgresql":
            from psycopg2.extras import execute_batch

            with conn.cursor() as cur:
                execute_batch(cur, sql, rows, page_size=1000)
                return cur.rowcount
        else:
            sql_local = _adapt_sql_for_sqlite(sql)
            cur = conn.executemany(sql_local, list(rows))
            return cur.rowcount


def run_readonly_ai_query(sql: str) -> tuple[list[str], list[dict[str, Any]], int]:
    """Execute a pre-validated read-only SELECT query with timeout & row cap."""
    eng = get_engine()
    t0 = time.perf_counter()
    with get_connection(readonly=True) as conn:
        if eng == "postgresql":
            with conn.cursor() as cur:
                cur.execute(sql)
                cols = [d[0] for d in cur.description] if cur.description else []
                raw = cur.fetchmany(Config.AI_SQL_MAX_ROWS)
                data = [_row_to_dict(cols, r) for r in raw]
        else:
            cur = conn.execute(sql)
            cols = [d[0] for d in cur.description] if cur.description else []
            raw = cur.fetchmany(Config.AI_SQL_MAX_ROWS)
            data = [_row_to_dict(cols, tuple(r)) for r in raw]
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    return cols, data, elapsed_ms


def month_expr(col: str = "sale_date") -> str:
    """Portable YYYY-MM expression for PostgreSQL & SQLite."""
    return f"TO_CHAR({col}, 'YYYY-MM')" if get_engine() == "postgresql" else f"substr({col}, 1, 7)"


def date_trunc_week_expr(col: str = "sale_date") -> str:
    """Portable week-start bucket expression."""
    if get_engine() == "postgresql":
        return f"TO_CHAR(DATE_TRUNC('week', {col}), 'YYYY-MM-DD')"
    return f"date({col}, '-' || ((strftime('%w', {col}) + 6) % 7) || ' days')"
