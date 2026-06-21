#!/usr/bin/env python3
"""Build investor-level completeness audit, tasks, and missing source resources."""

from __future__ import annotations

import csv
from pathlib import Path

from _common import RESOURCE_FIELDS, slug, write_tsv


ROOT = Path(__file__).resolve().parents[1]
INVESTORS = ROOT / "investors.tsv"
RESOURCES = ROOT / "resources.tsv"
EDGES = ROOT / "edges.tsv"
COMPLETENESS = ROOT / "investor_profile_completeness.tsv"
TASKS = ROOT / "investor_followup_tasks.tsv"
SOURCE_RESOURCES = ROOT / "investor_source_resources.tsv"

COMPLETENESS_FIELDS = [
    "person_id",
    "name_en",
    "category",
    "confidence",
    "resource_count",
    "edge_count",
    "source_url_count",
    "has_life_summary",
    "has_record_summary",
    "has_style_tags",
    "has_quote_or_principle",
    "has_official_resource",
    "has_book",
    "has_interview",
    "has_video",
    "has_blog",
    "has_paper",
    "has_performance_resource",
    "completeness_score",
    "coverage_tier",
    "missing_items",
]

TASK_FIELDS = [
    "person_id",
    "name_en",
    "category",
    "confidence",
    "coverage_tier",
    "priority",
    "next_action",
    "task_note",
    "missing_items",
]

OFFICIAL_TYPES = {"official_website", "official_profile", "official_bio", "official_history", "website"}
BOOK_TYPES = {"book", "book_pdf", "manual"}
INTERVIEW_TYPES = {"interview", "podcast"}
VIDEO_TYPES = {"video"}
BLOG_TYPES = {"blog", "official_blog", "essay", "letters", "memos"}
PAPER_TYPES = {"paper", "research"}
PERFORMANCE_TYPES = {"filing", "fund_profile", "award", "ranking", "data"}


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def bool_text(value: bool) -> str:
    return "yes" if value else "no"


def source_urls(row: dict[str, str]) -> list[str]:
    return [url.strip() for url in row.get("source_urls", "").split(";") if url.strip()]


def weak_text(value: str) -> bool:
    text = (value or "").strip()
    if not text:
        return True
    lowered = text.lower()
    return "research pending" in lowered or "requires follow-up" in lowered or "requires source review" in lowered


def resource_type_for_url(url: str) -> tuple[str, str]:
    lowered = url.lower()
    if "wikipedia.org" in lowered:
        return ("encyclopedia_profile", "Wikipedia")
    if "wikidata.org" in lowered:
        return ("wikidata_profile", "Wikidata")
    if "morningstar.com" in lowered:
        return ("ranking", "Morningstar")
    if "forbes.com" in lowered:
        return ("ranking", "Forbes")
    if "sec.gov" in lowered:
        return ("filing", "SEC")
    official_domains = {
        "pimco.com": "PIMCO",
        "doubleline.com": "DoubleLine",
        "bailliegifford.com": "Baillie Gifford",
        "scottishmortgage.com": "Scottish Mortgage",
        "oakmark.com": "Oakmark",
        "hillhouseinvestment.com": "Hillhouse",
        "point72.com": "Point72",
        "pag.com": "PAG",
        "troweprice.com": "T. Rowe Price",
        "jimrogers.com": "Jim Rogers",
        "beelandinterests.com": "Beeland Interests",
        "weijian-shan.com": "Weijian Shan",
        "berkshirehathaway.com": "Berkshire Hathaway",
    }
    for domain, publisher in official_domains.items():
        if domain in lowered:
            return ("official_profile", publisher)
    return ("profile_source", "Source URL")


def coverage_tier(score: int) -> str:
    if score >= 9:
        return "strong"
    if score >= 6:
        return "usable"
    if score >= 3:
        return "thin"
    return "minimal"


def main() -> int:
    investors = read_tsv(INVESTORS)
    resources = read_tsv(RESOURCES)
    edges = read_tsv(EDGES)

    resources_by_person: dict[str, list[dict[str, str]]] = {}
    for row in resources:
        resources_by_person.setdefault(row.get("person_id", ""), []).append(row)

    edges_by_person: dict[str, list[dict[str, str]]] = {}
    for row in edges:
        edges_by_person.setdefault(row.get("source_id", ""), []).append(row)

    completeness_rows: list[dict[str, str]] = []
    task_rows: list[dict[str, str]] = []
    source_resource_rows: list[dict[str, str]] = []
    existing_resource_keys = {(row.get("person_id", ""), row.get("url", "")) for row in resources}

    for investor in investors:
        pid = investor["id"]
        person_resources = resources_by_person.get(pid, [])
        person_edges = edges_by_person.get(pid, [])
        resource_types = {row.get("type", "") for row in person_resources}
        urls = source_urls(investor)

        has_life = not weak_text(investor.get("life_summary", ""))
        has_record = not weak_text(investor.get("record_summary", ""))
        has_style = bool(investor.get("style_tags", "").strip())
        has_quote = not weak_text(investor.get("quote_or_principle", ""))
        has_official = bool(resource_types & OFFICIAL_TYPES)
        has_book = bool(resource_types & BOOK_TYPES)
        has_interview = bool(resource_types & INTERVIEW_TYPES)
        has_video = bool(resource_types & VIDEO_TYPES)
        has_blog = bool(resource_types & BLOG_TYPES)
        has_paper = bool(resource_types & PAPER_TYPES)
        has_performance = bool(resource_types & PERFORMANCE_TYPES)

        checks = [
            has_life,
            has_record,
            has_style,
            has_quote,
            len(person_resources) > 0,
            len(person_edges) > 0,
            has_official,
            has_book,
            has_interview or has_video,
            has_blog or has_paper,
            has_performance,
        ]
        score = sum(1 for value in checks if value)
        missing: list[str] = []
        if not has_life:
            missing.append("life_summary")
        if not has_record:
            missing.append("record_summary")
        if not has_quote:
            missing.append("quote_or_principle")
        if not person_resources:
            missing.append("formal_resource")
        if not person_edges:
            missing.append("relationship_edge")
        if not has_official:
            missing.append("official_resource")
        if not has_interview and not has_video:
            missing.append("interview_or_video")
        if not has_book and not has_blog and not has_paper:
            missing.append("book_blog_or_paper")
        if not has_performance:
            missing.append("performance_source")

        tier = coverage_tier(score)
        completeness_rows.append(
            {
                "person_id": pid,
                "name_en": investor["name_en"],
                "category": investor["category"],
                "confidence": investor["confidence"],
                "resource_count": str(len(person_resources)),
                "edge_count": str(len(person_edges)),
                "source_url_count": str(len(urls)),
                "has_life_summary": bool_text(has_life),
                "has_record_summary": bool_text(has_record),
                "has_style_tags": bool_text(has_style),
                "has_quote_or_principle": bool_text(has_quote),
                "has_official_resource": bool_text(has_official),
                "has_book": bool_text(has_book),
                "has_interview": bool_text(has_interview),
                "has_video": bool_text(has_video),
                "has_blog": bool_text(has_blog),
                "has_paper": bool_text(has_paper),
                "has_performance_resource": bool_text(has_performance),
                "completeness_score": str(score),
                "coverage_tier": tier,
                "missing_items": ";".join(missing),
            }
        )

        if tier in {"minimal", "thin"} or missing:
            if "formal_resource" in missing:
                priority = "P0"
                next_action = "add_formal_resources"
            elif "performance_source" in missing:
                priority = "P1"
                next_action = "verify_performance_source"
            elif "quote_or_principle" in missing:
                priority = "P2"
                next_action = "collect_quote_or_principle"
            else:
                priority = "P3"
                next_action = "fill_profile_gaps"
            task_rows.append(
                {
                    "person_id": pid,
                    "name_en": investor["name_en"],
                    "category": investor["category"],
                    "confidence": investor["confidence"],
                    "coverage_tier": tier,
                    "priority": priority,
                    "next_action": next_action,
                    "task_note": "Improve formal profile coverage before treating as complete.",
                    "missing_items": ";".join(missing),
                }
            )

        for index, url in enumerate(urls, start=1):
            if (pid, url) in existing_resource_keys:
                continue
            rtype, publisher = resource_type_for_url(url)
            source_resource_rows.append(
                {
                    "id": f"r_{slug(pid)}_source_{index}",
                    "person_id": pid,
                    "type": rtype,
                    "title": investor["name_en"],
                    "publisher_or_platform": publisher,
                    "year_or_status": "active",
                    "url": url,
                    "note": "Backfilled from investors.source_urls.",
                }
            )
            existing_resource_keys.add((pid, url))

    write_tsv(COMPLETENESS, COMPLETENESS_FIELDS, completeness_rows)
    write_tsv(TASKS, TASK_FIELDS, task_rows)
    write_tsv(SOURCE_RESOURCES, RESOURCE_FIELDS, source_resource_rows)
    print(
        {
            "investor_profile_completeness": len(completeness_rows),
            "investor_followup_tasks": len(task_rows),
            "investor_source_resources": len(source_resource_rows),
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
