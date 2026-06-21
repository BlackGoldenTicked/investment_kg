#!/usr/bin/env python3
"""Build normalized performance-period/case rows from quantitative performance claims."""

from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLAIMS = ROOT / "investor_performance_claims.tsv"
PERIODS = ROOT / "performance_periods.tsv"

FIELDS = [
    "id",
    "person_id",
    "name_en",
    "category",
    "period_type",
    "period_label",
    "start_year",
    "end_year",
    "metric_text",
    "benchmark_or_context",
    "source_urls",
    "confidence",
    "notes",
]

YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")
RANGE_RE = re.compile(r"\b(19\d{2}|20\d{2})\s*[-–]\s*(19\d{2}|20\d{2})\b")
PERCENT_RE = re.compile(r"\b\d+(?:\.\d+)?\s*%")


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write_tsv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, delimiter="\t", fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def period_type(text: str) -> str:
    lowered = text.lower()
    if "morningstar" in lowered or "winner" in lowered or "hall of fame" in lowered or "midas" in lowered:
        return "award_or_ranking"
    if "founded" in lowered or "created" in lowered or "launched" in lowered or "formed" in lowered:
        return "firm_or_fund_inception"
    if "trade" in lowered or "short" in lowered or "crash" in lowered:
        return "trade_case"
    if "annually" in lowered or "return" in lowered or "returns" in lowered:
        return "return_period"
    return "track_record_period"


def years_for(text: str) -> tuple[str, str]:
    range_match = RANGE_RE.search(text)
    if range_match:
        return range_match.group(1), range_match.group(2)
    years = YEAR_RE.findall(text)
    if not years:
        return "", ""
    if len(years) == 1:
        return years[0], years[0]
    return years[0], years[-1]


def metric_text(text: str) -> str:
    percentages = PERCENT_RE.findall(text)
    if percentages:
        return "; ".join(percentages)
    lowered = text.lower()
    if "annually" in lowered:
        return "annualized return mentioned"
    if "outperformance" in lowered:
        return "outperformance mentioned"
    if "underperformance" in lowered:
        return "underperformance mentioned"
    if "return" in lowered or "returns" in lowered:
        return "return mentioned"
    return ""


def confidence_for(claim: dict[str, str], metric: str) -> str:
    if claim.get("evidence_strength") == "medium" and metric:
        return "medium"
    if metric:
        return "low"
    return "context_only"


def main() -> int:
    rows: list[dict[str, str]] = []
    for index, claim in enumerate(read_tsv(CLAIMS), start=1):
        if claim.get("metric_status") != "has_quant_or_period_hint":
            continue
        text = claim.get("claim_text", "")
        start_year, end_year = years_for(text)
        metric = metric_text(text)
        ptype = period_type(text)
        rows.append(
            {
                "id": f"pp_{len(rows) + 1:04d}",
                "person_id": claim["person_id"],
                "name_en": claim["name_en"],
                "category": claim["category"],
                "period_type": ptype,
                "period_label": text,
                "start_year": start_year,
                "end_year": end_year,
                "metric_text": metric,
                "benchmark_or_context": claim.get("claim_type", ""),
                "source_urls": claim.get("source_urls", ""),
                "confidence": confidence_for(claim, metric),
                "notes": "Derived from investor_performance_claims; verify exact returns, benchmark, fee basis and attribution before quantitative use.",
            }
        )

    write_tsv(PERIODS, rows)
    print({"performance_periods": len(rows)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
