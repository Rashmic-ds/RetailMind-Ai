"""
RetailMind AI — Automated Database Setup Script.

Applies the full DDL, indexes, views, triggers, and stored functions to either:
  - PostgreSQL (when DATABASE_URL is configured and reachable)
  - SQLite Local Mirror (database/retailmind_local.db) otherwise

Optionally generates & loads the complete synthetic dataset (20k/5k/100k/200k).
"""
from __future__ import annotations

import argparse
from pathlib import Path

from backend.config import Config
from backend.db import get_connection, get_db_info, init_engine


def apply_schema():
    engine = init_engine(force=True)
    db_dir = Path(Config.DATABASE_DIR)

    if engine == "postgresql":
        scripts = [
            "schema.sql",
            "indexes.sql",
            "views.sql",
            "functions_triggers.sql",
        ]
        with get_connection(readonly=False) as conn:
            with conn.cursor() as cur:
                for name in scripts:
                    sql_path = db_dir / name
                    print(f"[setup_db] Applying PostgreSQL {name}...")
                    cur.execute(sql_path.read_text(encoding="utf-8"))
        print("[setup_db] PostgreSQL schema, indexes, views, functions & triggers applied.")
        print("[setup_db] Optional: run database/readonly_role.sql as superuser for least-privilege AI queries.")
    else:
        sql_path = db_dir / "sqlite_schema.sql"
        print(f"[setup_db] Applying SQLite local mirror schema ({Config.SQLITE_PATH})...")
        with get_connection(readonly=False) as conn:
            conn.executescript(sql_path.read_text(encoding="utf-8"))
        print("[setup_db] SQLite local mirror schema applied.")
    return get_db_info()


def main():
    parser = argparse.ArgumentParser(description="Initialize RetailMind AI database.")
    parser.add_argument("--seed", action="store_true", help="Generate and load synthetic dataset")
    parser.add_argument("--no-reset", action="store_true", help="Do not clear existing rows when seeding")
    args = parser.parse_args()

    info = apply_schema()
    print(f"[setup_db] Active DB: {info['engine_label']}")
    if args.seed:
        from generate_data import generate_and_load
        generate_and_load(reset=not args.no_reset)


if __name__ == "__main__":
    main()
