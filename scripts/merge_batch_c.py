#!/usr/bin/env python3
"""Merge the Batch C curated investor/resource/edge files into the formal graph.

Idempotent: investors and resources dedup on id (resources also on person+url),
edges dedup on the canonical edge key. Reruns add nothing new.
"""

from __future__ import annotations

from pathlib import Path

from _common import read_rows, write_rows, edge_key


ROOT = Path(__file__).resolve().parents[1]


def merge_by_id(target: Path, source: Path) -> int:
    fields, existing = read_rows(target)
    _, incoming = read_rows(source)
    existing_ids = {row["id"] for row in existing}
    new = [row for row in incoming if row.get("id") not in existing_ids]
    write_rows(target, fields, existing + new)
    return len(new)


def merge_resources(target: Path, source: Path) -> int:
    fields, existing = read_rows(target)
    _, incoming = read_rows(source)
    existing_ids = {row["id"] for row in existing}
    existing_person_urls = {(row.get("person_id", ""), row.get("url", "")) for row in existing}
    new = []
    for row in incoming:
        key = (row.get("person_id", ""), row.get("url", ""))
        if row.get("id") in existing_ids or key in existing_person_urls:
            continue
        new.append(row)
        existing_ids.add(row["id"])
        existing_person_urls.add(key)
    write_rows(target, fields, existing + new)
    return len(new)


def merge_edges(target: Path, source: Path) -> int:
    fields, existing = read_rows(target)
    _, incoming = read_rows(source)
    seen = {edge_key(row) for row in existing}
    new = []
    for row in incoming:
        key = edge_key(row)
        if key in seen:
            continue
        new.append(row)
        seen.add(key)
    write_rows(target, fields, existing + new)
    return len(new)


def main() -> int:
    inv = merge_by_id(ROOT / "investors.tsv", ROOT / "batch_c_investors.tsv")
    res = merge_resources(ROOT / "resources.tsv", ROOT / "batch_c_resources.tsv")
    edg = merge_edges(ROOT / "edges.tsv", ROOT / "batch_c_edges.tsv")
    print({"investors": inv, "resources": res, "edges": edg})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
