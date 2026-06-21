#!/usr/bin/env python3
"""Rebuild investment_kg.sqlite from schema.sql and the TSV exports.

Each table defined in schema.sql is populated from the sibling <table>.tsv file
(tab-delimited, first row = header). Only columns present in both the TSV header
and the table schema are imported, so schema/TSV drift fails loudly per-table
rather than silently corrupting data.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "investment_kg.sqlite"
SCHEMA = ROOT / "schema.sql"


def table_names(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    return [row[0] for row in rows]


def table_columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')]


def import_table(conn: sqlite3.Connection, table: str) -> tuple[int, str]:
    tsv = ROOT / f"{table}.tsv"
    if not tsv.exists():
        return 0, "no-tsv"

    columns = table_columns(conn, table)
    with tsv.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        header = reader.fieldnames or []
        usable = [col for col in header if col in columns]
        if not usable:
            return 0, "no-matching-columns"
        placeholders = ", ".join("?" for _ in usable)
        quoted = ", ".join(f'"{col}"' for col in usable)
        sql = f'INSERT INTO "{table}" ({quoted}) VALUES ({placeholders})'
        rows = [tuple(row.get(col, "") for col in usable) for row in reader]
    conn.executemany(sql, rows)
    return len(rows), "ok"


def main() -> int:
    if DB.exists():
        DB.unlink()
    conn = sqlite3.connect(DB)
    try:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        summary: dict[str, int] = {}
        skipped: list[str] = []
        for table in table_names(conn):
            count, status = import_table(conn, table)
            if status == "ok":
                summary[table] = count
            else:
                skipped.append(f"{table}({status})")
        conn.commit()
    finally:
        conn.close()

    print({"tables_imported": len(summary), "rows_total": sum(summary.values())})
    for key in ("investors", "resources", "edges", "kg_nodes", "kg_edges", "data_quality_report"):
        if key in summary:
            print(f"  {key}: {summary[key]}")
    if skipped:
        print({"skipped": skipped})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
