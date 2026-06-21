#!/usr/bin/env python3
"""Apply Batch B thin-profile upgrades: field patches, resources, and edges.

Profile patches overwrite only the non-empty fields supplied per investor id,
leaving every other column untouched (immutable-style field update). Resource
and edge merges are idempotent (dedup on id / person+url / edge key).
"""

from __future__ import annotations

import sys
from pathlib import Path

from _common import read_rows, write_rows, edge_key


ROOT = Path(__file__).resolve().parents[1]


def apply_patches(target: Path, patch: Path) -> int:
    fields, rows = read_rows(target)
    _, patches = read_rows(patch)
    by_id = {row["id"]: row for row in rows}
    patched = 0
    for p in patches:
        row = by_id.get(p.get("id", ""))
        if not row:
            continue
        changed = False
        for key, value in p.items():
            if key == "id" or not value.strip():
                continue
            if row.get(key, "") != value:
                row[key] = value
                changed = True
        if changed:
            patched += 1
    write_rows(target, fields, rows)
    return patched


def merge_resources(target: Path, source: Path) -> int:
    fields, existing = read_rows(target)
    _, incoming = read_rows(source)
    ids = {row["id"] for row in existing}
    person_urls = {(row.get("person_id", ""), row.get("url", "")) for row in existing}
    new = []
    for row in incoming:
        key = (row.get("person_id", ""), row.get("url", ""))
        if row.get("id") in ids or key in person_urls:
            continue
        new.append(row)
        ids.add(row["id"])
        person_urls.add(key)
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


def main(argv: list[str]) -> int:
    prefix = argv[1] if len(argv) > 1 else "batch_b"
    patched = apply_patches(ROOT / "investors.tsv", ROOT / f"{prefix}_profile_patches.tsv")
    res = merge_resources(ROOT / "resources.tsv", ROOT / f"{prefix}_resources.tsv")
    edg = merge_edges(ROOT / "edges.tsv", ROOT / f"{prefix}_edges.tsv")
    print({"prefix": prefix, "profiles_patched": patched, "resources": res, "edges": edg})
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
