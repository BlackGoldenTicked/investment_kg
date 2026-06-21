#!/usr/bin/env python3
"""Build graph-import node and edge export tables from the investment KG workbooks."""

from __future__ import annotations

import csv
from pathlib import Path

from _common import slug


ROOT = Path(__file__).resolve().parents[1]
KG_NODES = ROOT / "kg_nodes.tsv"
KG_EDGES = ROOT / "kg_edges.tsv"

NODE_FIELDS = [
    "id",
    "node_type",
    "label",
    "name",
    "category",
    "status",
    "confidence",
    "source_table",
    "source_id",
]

EDGE_FIELDS = [
    "id",
    "source_id",
    "relation",
    "target_id",
    "evidence_url",
    "source_table",
    "note",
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


def node_id(prefix: str, raw_id: str) -> str:
    return f"{prefix}:{raw_id}"


def add_node(
    nodes: list[dict[str, str]],
    seen: set[str],
    raw_id: str,
    node_type: str,
    label: str,
    name: str,
    category: str,
    status: str,
    confidence: str,
    source_table: str,
    source_id: str,
) -> str:
    nid = raw_id
    if nid not in seen:
        seen.add(nid)
        nodes.append(
            {
                "id": nid,
                "node_type": node_type,
                "label": label,
                "name": name,
                "category": category,
                "status": status,
                "confidence": confidence,
                "source_table": source_table,
                "source_id": source_id,
            }
        )
    return nid


def add_edge(
    edges: list[dict[str, str]],
    seen: set[tuple[str, str, str]],
    source_id: str,
    relation: str,
    target_id: str,
    evidence_url: str,
    source_table: str,
    note: str,
) -> None:
    if not source_id or not target_id:
        return
    key = (source_id, relation, target_id)
    if key in seen:
        return
    seen.add(key)
    edges.append(
        {
            "id": f"kge_{len(edges) + 1:06d}",
            "source_id": source_id,
            "relation": relation,
            "target_id": target_id,
            "evidence_url": evidence_url,
            "source_table": source_table,
            "note": note,
        }
    )


def main() -> int:
    nodes: list[dict[str, str]] = []
    edges: list[dict[str, str]] = []
    seen_nodes: set[str] = set()
    seen_edges: set[tuple[str, str, str]] = set()

    investor_nodes: dict[str, str] = {}
    for row in read_tsv(ROOT / "investors.tsv"):
        nid = add_node(
            nodes,
            seen_nodes,
            node_id("investor", row["id"]),
            "Investor",
            "Investor",
            row["name_en"],
            row["category"],
            "in_main_graph",
            row["confidence"],
            "investors",
            row["id"],
        )
        investor_nodes[row["id"]] = nid

    for row in read_tsv(ROOT / "resources.tsv"):
        rid = add_node(
            nodes,
            seen_nodes,
            node_id("resource", row["id"]),
            "Resource",
            row["type"],
            row["title"],
            row["type"],
            row["year_or_status"],
            "",
            "resources",
            row["id"],
        )
        target = investor_nodes.get(row.get("person_id", ""))
        if target:
            add_edge(edges, seen_edges, target, "HAS_RESOURCE", rid, row.get("url", ""), "resources", row.get("note", ""))

    for row in read_tsv(ROOT / "investor_followup_tasks.tsv"):
        tid = add_node(
            nodes,
            seen_nodes,
            node_id("investor_task", row["person_id"]),
            "Task",
            "InvestorTask",
            row["next_action"],
            row["category"],
            row["coverage_tier"],
            row["confidence"],
            "investor_followup_tasks",
            row["person_id"],
        )
        investor = investor_nodes.get(row.get("person_id", ""))
        if investor:
            add_edge(edges, seen_edges, investor, "HAS_FOLLOWUP_TASK", tid, "", "investor_followup_tasks", row.get("missing_items", ""))

    for row in read_tsv(ROOT / "investor_performance_claims.tsv"):
        pid = add_node(
            nodes,
            seen_nodes,
            node_id("performance_claim", row["id"]),
            "PerformanceClaim",
            row["claim_type"],
            row["claim_text"],
            row["category"],
            row["metric_status"],
            row["evidence_strength"],
            "investor_performance_claims",
            row["id"],
        )
        investor = investor_nodes.get(row.get("person_id", ""))
        if investor:
            add_edge(edges, seen_edges, investor, "HAS_PERFORMANCE_CLAIM", pid, row.get("source_urls", ""), "investor_performance_claims", row.get("notes", ""))

    for row in read_tsv(ROOT / "performance_periods.tsv"):
        pid = add_node(
            nodes,
            seen_nodes,
            node_id("performance_period", row["id"]),
            "PerformancePeriod",
            row["period_type"],
            row["period_label"],
            row["category"],
            row["confidence"],
            row["confidence"],
            "performance_periods",
            row["id"],
        )
        investor = investor_nodes.get(row.get("person_id", ""))
        if investor:
            add_edge(edges, seen_edges, investor, "HAS_PERFORMANCE_PERIOD", pid, row.get("source_urls", ""), "performance_periods", row.get("notes", ""))

    for row in read_tsv(ROOT / "investor_principles.tsv"):
        pid = add_node(
            nodes,
            seen_nodes,
            node_id("principle", row["id"]),
            "Principle",
            row["principle_type"],
            row["principle_text"],
            row["category"],
            row["source_status"],
            "",
            "investor_principles",
            row["id"],
        )
        investor = investor_nodes.get(row.get("person_id", ""))
        if investor:
            add_edge(edges, seen_edges, investor, "HAS_PRINCIPLE", pid, "", "investor_principles", row.get("notes", ""))

    for row in read_tsv(ROOT / "edges.tsv"):
        source = investor_nodes.get(row.get("source_id", "")) or node_id("external", row.get("source_id", ""))
        target_raw = row.get("target_id", "") or f"target_{slug(row.get('target_label', 'unknown'))}"
        target = add_node(
            nodes,
            seen_nodes,
            node_id("target", target_raw),
            "ExternalEntity",
            row.get("relation", ""),
            row.get("target_label", ""),
            "",
            "",
            "",
            "edges",
            target_raw,
        )
        add_edge(edges, seen_edges, source, row.get("relation", "RELATED_TO"), target, row.get("evidence_url", ""), "edges", row.get("note", ""))

    write_tsv(KG_NODES, NODE_FIELDS, nodes)
    write_tsv(KG_EDGES, EDGE_FIELDS, edges)
    print({"kg_nodes": len(nodes), "kg_edges": len(edges)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
