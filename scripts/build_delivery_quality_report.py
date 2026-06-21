#!/usr/bin/env python3
"""Build delivery manifest and quality report for the investment KG package.

Scoped to the formal investor graph; the candidate pool has been removed, so
all candidate-pool checks and artifacts are gone. Investor/KG check IDs are
kept stable (Q006, Q030, Q032, ...) for continuity with the run ledger.
"""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "delivery_manifest.tsv"
QUALITY = ROOT / "data_quality_report.tsv"

MANIFEST_FIELDS = [
    "file_name",
    "artifact_type",
    "row_count",
    "primary_key",
    "description",
]

QUALITY_FIELDS = [
    "check_id",
    "check_name",
    "status",
    "observed_value",
    "expected_value",
    "severity",
    "notes",
]

ARTIFACTS = [
    ("investors.tsv", "formal_table", "id", "Formal investor/person master table."),
    ("resources.tsv", "formal_table", "id", "Formal resources attached to investors."),
    ("edges.tsv", "formal_table", "", "Formal relationship table."),
    ("investor_profile_completeness.tsv", "audit_table", "person_id", "Investor profile completeness audit."),
    ("investor_followup_tasks.tsv", "task_table", "person_id", "Investor follow-up task ledger."),
    ("investor_performance_claims.tsv", "derived_table", "id", "Structured performance/case claims."),
    ("investor_principles.tsv", "derived_table", "id", "Structured non-pending principles."),
    ("performance_periods.tsv", "derived_table", "id", "Structured performance period/case rows."),
    ("kg_nodes.tsv", "graph_export", "id", "Unified graph node export."),
    ("kg_edges.tsv", "graph_export", "id", "Unified graph edge export."),
    ("delivery_manifest.tsv", "audit_table", "file_name", "Delivery artifact manifest."),
    ("data_quality_report.tsv", "audit_table", "check_id", "Delivery quality checks and metrics."),
    ("extraction_runs.tsv", "audit_table", "run_id", "Extraction and transformation run ledger."),
    ("schema.sql", "schema", "", "SQLite schema."),
    ("investment_kg.sqlite", "database", "", "Local SQLite database generated from TSV files."),
    ("README.md", "documentation", "", "Human-readable package notes."),
]


def read_tsv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write_tsv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, delimiter="\t", fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def row_count(file_name: str) -> str:
    if file_name == "delivery_manifest.tsv":
        return str(len(ARTIFACTS))
    path = ROOT / file_name
    if not path.exists():
        return ""
    if path.suffix == ".tsv":
        return str(len(read_tsv(path)))
    return ""


def count_where(rows: list[dict[str, str]], field: str, value: str) -> int:
    return sum(1 for row in rows if row.get(field, "") == value)


def duplicate_count(rows: list[dict[str, str]], field: str) -> int:
    values = [row.get(field, "") for row in rows if row.get(field, "")]
    return len(values) - len(set(values))


def quality_row(
    check_id: str,
    name: str,
    status: str,
    observed: str,
    expected: str,
    severity: str,
    notes: str,
) -> dict[str, str]:
    return {
        "check_id": check_id,
        "check_name": name,
        "status": status,
        "observed_value": observed,
        "expected_value": expected,
        "severity": severity,
        "notes": notes,
    }


def pass_fail(
    check_id: str,
    name: str,
    ok: bool,
    observed: str,
    expected: str,
    severity: str,
    notes: str,
) -> dict[str, str]:
    return quality_row(check_id, name, "pass" if ok else "fail", observed, expected, severity, notes)


def main() -> int:
    investors = read_tsv(ROOT / "investors.tsv")
    resources = read_tsv(ROOT / "resources.tsv")
    edges = read_tsv(ROOT / "edges.tsv")
    kg_nodes = read_tsv(ROOT / "kg_nodes.tsv")
    kg_edges = read_tsv(ROOT / "kg_edges.tsv")
    investor_completeness = read_tsv(ROOT / "investor_profile_completeness.tsv")
    investor_tasks = read_tsv(ROOT / "investor_followup_tasks.tsv")
    performance_claims = read_tsv(ROOT / "investor_performance_claims.tsv")
    principles = read_tsv(ROOT / "investor_principles.tsv")
    performance_periods = read_tsv(ROOT / "performance_periods.tsv")

    investor_ids = {row["id"] for row in investors}
    orphan_investor_tasks = sum(1 for row in investor_tasks if row.get("person_id") not in investor_ids)
    node_ids = {row["id"] for row in kg_nodes}
    investor_node_ids = {row["source_id"] for row in kg_nodes if row.get("node_type") == "Investor"}
    missing_investor_nodes = sum(1 for row in investors if row["id"] not in investor_node_ids)

    quality_rows = [
        pass_fail("Q001", "formal investors expanded beyond seed", len(investors) >= 197, str(len(investors)), ">=197", "major", "Main graph has grown beyond the initial small seed."),
        pass_fail("Q005", "investor completeness covers formal investors", len(investor_completeness) == len(investors), str(len(investor_completeness)), str(len(investors)), "critical", "Every formal investor must have a completeness row."),
        pass_fail("Q006", "investor follow-up tasks reference valid investors", orphan_investor_tasks == 0 and len(investor_tasks) <= len(investors), f"{len(investor_tasks)} tasks / {orphan_investor_tasks} orphans", f"<={len(investors)} tasks, 0 orphans", "critical", "Follow-up tasks must reference real investors; fully completed profiles legitimately have no task."),
        pass_fail("Q007", "performance claims cover formal investors", len(performance_claims) == len(investors), str(len(performance_claims)), str(len(investors)), "critical", "Every formal investor must have a performance/case claim."),
        pass_fail("Q008", "unique investor ids", duplicate_count(investors, "id") == 0, str(duplicate_count(investors, "id")), "0", "critical", "No duplicate investor ids."),
        pass_fail("Q010", "unique resource ids", duplicate_count(resources, "id") == 0, str(duplicate_count(resources, "id")), "0", "critical", "No duplicate formal resource ids."),
        pass_fail("Q011", "unique performance period ids", duplicate_count(performance_periods, "id") == 0, str(duplicate_count(performance_periods, "id")), "0", "critical", "No duplicate performance period ids."),
        pass_fail("Q012", "unique kg node ids", duplicate_count(kg_nodes, "id") == 0, str(duplicate_count(kg_nodes, "id")), "0", "critical", "No duplicate graph node ids."),
        pass_fail("Q013", "unique kg edge ids", duplicate_count(kg_edges, "id") == 0, str(duplicate_count(kg_edges, "id")), "0", "critical", "No duplicate graph edge ids."),
        pass_fail("Q014", "kg edge sources resolve", sum(1 for row in kg_edges if row["source_id"] not in node_ids) == 0, str(sum(1 for row in kg_edges if row["source_id"] not in node_ids)), "0", "critical", "No dangling graph edge source."),
        pass_fail("Q015", "kg edge targets resolve", sum(1 for row in kg_edges if row["target_id"] not in node_ids) == 0, str(sum(1 for row in kg_edges if row["target_id"] not in node_ids)), "0", "critical", "No dangling graph edge target."),
        pass_fail("Q016", "all investor rows exported as graph nodes", missing_investor_nodes == 0, str(missing_investor_nodes), "0", "critical", "Every formal investor should have an Investor node."),
        quality_row("Q022", "formal resources count", "info", str(len(resources)), ">=0", "info", "Formal resources attached to promoted investors."),
        quality_row("Q023", "formal relationship edges count", "info", str(len(edges)), ">=0", "info", "Formal relationship edges."),
        quality_row("Q025", "kg nodes count", "info", str(len(kg_nodes)), ">=0", "info", "Unified graph node export size."),
        quality_row("Q026", "kg edges count", "info", str(len(kg_edges)), ">=0", "info", "Unified graph edge export size."),
        quality_row("Q030", "investor thin profiles", "warning" if count_where(investor_completeness, "coverage_tier", "thin") else "pass", str(count_where(investor_completeness, "coverage_tier", "thin")), "0 ideal", "major", "Thin formal profiles need biography, resources, relationships, or performance detail."),
        quality_row("Q031", "investor usable profiles", "info", str(count_where(investor_completeness, "coverage_tier", "usable")), ">=0", "info", "Profiles with enough basic coverage for graph use."),
        quality_row("Q032", "investor performance verification tasks", "warning" if count_where(investor_tasks, "next_action", "verify_performance_source") else "pass", str(count_where(investor_tasks, "next_action", "verify_performance_source")), "0 ideal", "major", "Most formal profiles still need primary performance verification."),
        quality_row("Q033", "investor principles extracted", "info", str(len(principles)), ">=0", "info", "Non-pending principles or quote-like records extracted."),
        quality_row("Q034", "performance periods extracted", "info", str(len(performance_periods)), ">=0", "info", "Period/case rows extracted from claims with year or metric hints."),
        quality_row("Q040", "investor strong profiles", "info", str(count_where(investor_completeness, "coverage_tier", "strong")), ">=0", "info", "Profiles with rich biography, sources, relationships and performance evidence."),
    ]
    write_tsv(QUALITY, QUALITY_FIELDS, quality_rows)

    manifest_rows = [
        {
            "file_name": file_name,
            "artifact_type": artifact_type,
            "row_count": row_count(file_name),
            "primary_key": primary_key,
            "description": description,
        }
        for file_name, artifact_type, primary_key, description in ARTIFACTS
    ]
    write_tsv(MANIFEST, MANIFEST_FIELDS, manifest_rows)

    print({
        "delivery_manifest": len(manifest_rows),
        "data_quality_report": len(quality_rows),
        "failed_checks": sum(1 for row in quality_rows if row["status"] == "fail"),
        "warning_checks": sum(1 for row in quality_rows if row["status"] == "warning"),
        "known_gaps": sum(1 for row in quality_rows if row["status"] == "known_gap"),
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
