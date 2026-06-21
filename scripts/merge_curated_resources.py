#!/usr/bin/env python3
"""Merge a curated resource batch into formal resources.tsv with dedup.

Usage:
    python3 scripts/merge_curated_resources.py <curated_batch.tsv>

Dedups on resource id and on (person_id, url) so reruns are idempotent and we
never attach the same source URL to a person twice.
"""

from __future__ import annotations

import sys
from pathlib import Path

from _common import read_rows, write_rows


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "resources.tsv"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("error: expected exactly one curated batch path", file=sys.stderr)
        return 2

    source = Path(argv[1])
    if not source.is_absolute():
        source = ROOT / source
    if not source.exists():
        print(f"error: curated batch not found: {source}", file=sys.stderr)
        return 2

    fields, existing_rows = read_rows(TARGET)
    _, new_rows = read_rows(source)

    existing_ids = {row["id"] for row in existing_rows}
    existing_person_urls = {
        (row.get("person_id", ""), row.get("url", "")) for row in existing_rows
    }

    append_rows: list[dict[str, str]] = []
    skipped = 0
    for row in new_rows:
        key = (row.get("person_id", ""), row.get("url", ""))
        if row.get("id") in existing_ids or key in existing_person_urls:
            skipped += 1
            continue
        append_rows.append(row)
        existing_ids.add(row["id"])
        existing_person_urls.add(key)

    write_rows(TARGET, fields, existing_rows + append_rows)
    print({"appended": len(append_rows), "skipped": skipped, "total": len(existing_rows) + len(append_rows)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
