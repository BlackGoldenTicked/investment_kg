#!/usr/bin/env python3
"""Shared TSV helpers for the investment knowledge-graph build scripts.

Extracted so the core pipeline no longer depends on candidate-pool modules.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path


RESOURCE_FIELDS = ["id", "person_id", "type", "title", "publisher_or_platform", "year_or_status", "url", "note"]
EDGE_FIELDS = ["source_id", "relation", "target_id", "target_label", "start_year", "end_year", "evidence_url", "note"]


def slug(text: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return value or "unknown"


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write_tsv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, delimiter="\t", fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        return list(reader.fieldnames or []), list(reader)


def write_rows(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, delimiter="\t", fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def edge_key(row: dict[str, str]) -> tuple[str, ...]:
    return (
        row.get("source_id", ""),
        row.get("relation", ""),
        row.get("target_id", ""),
        row.get("target_label", ""),
        row.get("evidence_url", ""),
    )
