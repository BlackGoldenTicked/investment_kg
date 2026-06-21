#!/usr/bin/env python3
"""Derive structured performance claims and principles from investor profiles."""

from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INVESTORS = ROOT / "investors.tsv"
COMPLETENESS = ROOT / "investor_profile_completeness.tsv"
PERFORMANCE = ROOT / "investor_performance_claims.tsv"
PRINCIPLES = ROOT / "investor_principles.tsv"

PERFORMANCE_FIELDS = [
    "id",
    "person_id",
    "name_en",
    "category",
    "claim_type",
    "claim_text",
    "metric_status",
    "evidence_strength",
    "source_urls",
    "notes",
]

PRINCIPLE_FIELDS = [
    "id",
    "person_id",
    "name_en",
    "category",
    "principle_text",
    "principle_type",
    "source_status",
    "notes",
]

QUANT_PATTERN = re.compile(r"(\d+(?:\.\d+)?\s*%|\b\d{4}\b|CAGR|annually|annual|return|outperformance|underperformance)", re.I)
PRIVATE_TERMS = ["private", "vary", "not disclosed", "research pending", "requires follow-up"]


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write_tsv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, delimiter="\t", fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def metric_status(text: str) -> str:
    lowered = text.lower()
    if any(term in lowered for term in PRIVATE_TERMS):
        return "needs_verification"
    if QUANT_PATTERN.search(text):
        return "has_quant_or_period_hint"
    return "qualitative_claim"


def claim_type(category: str, text: str) -> str:
    lowered = text.lower()
    if category == "venture" or "midas" in lowered or "investment" in lowered:
        return "case_or_platform_track_record"
    if category in {"trader", "macro"} or "trade" in lowered:
        return "trade_track_record"
    if "fund" in lowered or "return" in lowered or "manager" in lowered:
        return "fund_track_record"
    return "profile_track_record"


def evidence_strength(source_urls: str, completeness: dict[str, str], metric: str) -> str:
    if metric == "needs_verification":
        return "weak"
    resource_count = int(completeness.get("resource_count") or 0)
    if resource_count >= 2 and source_urls:
        return "medium"
    if source_urls:
        return "low"
    return "missing_source"


def principle_type(text: str) -> str:
    lowered = text.lower()
    if any(term in lowered for term in ["risk", "loss", "downside", "capital"]):
        return "risk_management"
    if any(term in lowered for term in ["value", "price", "cheap", "bargain", "margin"]):
        return "valuation"
    if any(term in lowered for term in ["growth", "compound", "long", "quality"]):
        return "quality_growth"
    if any(term in lowered for term in ["data", "model", "quant", "edge"]):
        return "quant_process"
    return "general_principle"


def main() -> int:
    completeness_by_id = {row["person_id"]: row for row in read_tsv(COMPLETENESS)}
    performance_rows: list[dict[str, str]] = []
    principle_rows: list[dict[str, str]] = []

    for index, investor in enumerate(read_tsv(INVESTORS), start=1):
        pid = investor["id"]
        record = investor.get("record_summary", "").strip()
        metric = metric_status(record)
        complete = completeness_by_id.get(pid, {})
        performance_rows.append(
            {
                "id": f"pc_{index:04d}",
                "person_id": pid,
                "name_en": investor["name_en"],
                "category": investor["category"],
                "claim_type": claim_type(investor["category"], record),
                "claim_text": record,
                "metric_status": metric,
                "evidence_strength": evidence_strength(investor.get("source_urls", ""), complete, metric),
                "source_urls": investor.get("source_urls", ""),
                "notes": "Derived from investors.record_summary; verify against primary performance sources before treating as audited return data.",
            }
        )
        principle = investor.get("quote_or_principle", "").strip()
        if principle and principle != "Research pending.":
            principle_rows.append(
                {
                    "id": f"ip_{len(principle_rows) + 1:04d}",
                    "person_id": pid,
                    "name_en": investor["name_en"],
                    "category": investor["category"],
                    "principle_text": principle,
                    "principle_type": principle_type(principle),
                    "source_status": "profile_text",
                    "notes": "Derived from investors.quote_or_principle; quote wording should be checked before verbatim reuse.",
                }
            )

    write_tsv(PERFORMANCE, PERFORMANCE_FIELDS, performance_rows)
    write_tsv(PRINCIPLES, PRINCIPLE_FIELDS, principle_rows)
    print({"investor_performance_claims": len(performance_rows), "investor_principles": len(principle_rows)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
