#!/usr/bin/env python3
"""Merge investor source resource backfill into formal resources.tsv."""

from __future__ import annotations

from pathlib import Path

from _common import read_rows, write_rows


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "resources.tsv"
SOURCE = ROOT / "investor_source_resources.tsv"


def main() -> int:
    fields, existing_rows = read_rows(TARGET)
    _, new_rows = read_rows(SOURCE)
    existing_ids = {row["id"] for row in existing_rows}
    existing_person_urls = {(row.get("person_id", ""), row.get("url", "")) for row in existing_rows}
    append_rows = [
        row
        for row in new_rows
        if row.get("id") not in existing_ids
        and (row.get("person_id", ""), row.get("url", "")) not in existing_person_urls
    ]
    write_rows(TARGET, fields, existing_rows + append_rows)
    print({"resources.tsv": len(append_rows)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
