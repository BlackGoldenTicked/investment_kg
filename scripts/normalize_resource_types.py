#!/usr/bin/env python3
"""Normalize generic source resource types when a URL domain is recognizable."""

from __future__ import annotations

import csv
from pathlib import Path

from build_investor_profile_audit import resource_type_for_url


ROOT = Path(__file__).resolve().parents[1]
RESOURCES = ROOT / "resources.tsv"


def main() -> int:
    with RESOURCES.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        rows = list(reader)
        fields = reader.fieldnames or []

    updated = 0
    for row in rows:
        if row.get("type") != "profile_source":
            continue
        new_type, publisher = resource_type_for_url(row.get("url", ""))
        if new_type == "profile_source":
            continue
        row["type"] = new_type
        row["publisher_or_platform"] = publisher
        updated += 1

    with RESOURCES.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, delimiter="\t", fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)

    print({"resources_normalized": updated})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
