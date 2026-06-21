#!/usr/bin/env python3
"""Build the static web visualization payload (web/data.js) from the TSV graph.

Reads the formal knowledge-graph TSV exports and emits a single JavaScript file
that assigns ``window.KG = {...}``. The website loads this via ``<script src>`` so
it works fully offline over the ``file://`` protocol (no fetch/CORS).

Run from anywhere:

    python3 scripts/build_web_data.py

The build is deterministic and idempotent; it never mutates the source TSVs.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

# Allow running as a script without package install.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import read_tsv  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
OUT_FILE = WEB_DIR / "data.js"

# --- Tunable build-time constants (see plan "待实现期决定") ----------------------

# Inferred "same institution" links: only connect investors when an organization
# is shared by at most this many people, to avoid combinatorial edge explosion.
SHARED_ORG_MAX_PEOPLE = 6

# Radius mapping bounds (pixels) for terrain node prominence.
R_MIN = 12.0
R_MAX = 28.0

# Person-to-person relation -> link type (mirrors the design demo's semantics).
RELATION_LINK_TYPE = {
    "MENTORED_BY": 1,
    "MENTORED_NETWORK": 1,
    "WORKED_WITH": 2,
    "PARTNERED_WITH": 2,
    "COFOUNDED": 2,
    "INFLUENCED": 3,
    "INFLUENCED_BY": 3,
    "ADVERSARY_OF": 3,
}

# Relations whose (org) target implies a shared affiliation between investors.
SHARED_ORG_RELATIONS = {"FOUNDED", "WORKED_AT", "LED", "COFOUNDED"}

# Category -> Chinese display name + normalized peak coordinate (0..1 of canvas).
# Layout echoes the demo's geographic metaphor (value/quality NW-N, quant E, etc).
CATEGORY_PEAKS: dict[str, tuple[str, float, float]] = {
    "master": ("宗师", 0.50, 0.18),
    "fund_manager": ("基金经理", 0.26, 0.34),
    "venture": ("风险投资", 0.76, 0.28),
    "private_equity": ("私募股权", 0.80, 0.55),
    "trader": ("交易员", 0.16, 0.60),
    "macro": ("全球宏观", 0.46, 0.48),
    "quant": ("量化系统", 0.84, 0.78),
    "allocator": ("资产配置", 0.30, 0.80),
    "fixed_income": ("固定收益", 0.56, 0.80),
    "real_assets": ("实物资产", 0.66, 0.66),
    "retail_or_independent": ("个人投资者", 0.50, 0.62),
}

# Macro-region grouping. Each entry: key -> (display name, peak x, peak y).
REGION_PEAKS: dict[str, tuple[str, float, float]] = {
    "us": ("美国", 0.30, 0.30),
    "china": ("中国", 0.74, 0.30),
    "uk": ("英国", 0.20, 0.62),
    "europe": ("欧洲其他", 0.50, 0.22),
    "india": ("印度", 0.82, 0.60),
    "asia": ("亚洲其他", 0.66, 0.78),
    "other": ("其他地区", 0.34, 0.80),
}


# 投资风格门派（八大流派），峰位沿用 investment-terrain.html 的地理隐喻布局。
STYLE_PEAKS: dict[str, tuple[str, float, float]] = {
    "value": ("价值投资", 0.26, 0.30),
    "quality": ("品质成长", 0.50, 0.18),
    "growth": ("成长创投", 0.74, 0.26),
    "trader": ("趋势交易", 0.18, 0.62),
    "macro": ("全球宏观", 0.46, 0.48),
    "quant": ("量化系统", 0.80, 0.55),
    "index": ("指数配置", 0.32, 0.82),
    "activist": ("事件维权", 0.68, 0.80),
}

# 关键词 → 门派打分表（对小写化后的 style_tag 做子串匹配）。
STYLE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "quant": ("quant", "systematic", "multi-strategy", "arbitrage", "statistical", "algorithmic", "factor"),
    "activist": ("activis", "event-driven", "distressed", "restructuring", "merger", "shareholder", "special situation"),
    "macro": ("macro", "currenc", "commodit", "fixed income", "credit", "rates", "emerging market",
              "global equit", "india equit", "a-share", "bond", "sovereign"),
    "trader": ("trend following", "momentum", "speculat", "technical", "long-short", "hedge fund", "futures", "cta"),
    "growth": ("venture", "startup", "seed", "early-stage", "late-stage", "growth", "technology", "software",
               "angel", "private market", "private equity", "public/private", "platform", "tiger cub", "biotech"),
    "quality": ("quality", "compounding", "moat", "buy and hold", "consumer"),
    "value": ("value", "contrarian", "concentrated", "long-term"),
    "index": ("index", "passive", "asset allocation", "manager research", "fund management",
              "etf", "endowment", "diversif", "fund-of-fund", "allocation"),
}

# 平局/无标签时的优先级（越靠前越"专精"，优先胜出）。
STYLE_PRIORITY = ("quant", "activist", "macro", "trader", "growth", "value", "quality", "index")

# 人→机构关系：用于个人面板的机构关系点线图。
ORG_REL_CN = {
    "FOUNDED": "创立", "COFOUNDED": "联合创立", "LED": "执掌", "WORKED_AT": "任职",
    "MANAGED": "管理", "INVESTED_IN": "投资", "ASSOCIATED_WITH": "关联", "AUTHORED": "著有",
}


# 无任何标签命中时按 category 兜底。
CATEGORY_STYLE_FALLBACK = {
    "venture": "growth", "private_equity": "growth", "trader": "trader", "quant": "quant",
    "macro": "macro", "fixed_income": "macro", "allocator": "index", "master": "value",
    "real_assets": "macro", "retail_or_independent": "value", "fund_manager": "value",
}


def classify_style(tags: list[str], category: str) -> str:
    """Assign an investor to one of the eight style schools from style_tags."""
    scores: dict[str, int] = {school: 0 for school in STYLE_PEAKS}
    for tag in tags:
        low = tag.lower()
        for school, keywords in STYLE_KEYWORDS.items():
            if any(kw in low for kw in keywords):
                scores[school] += 1
    best = max(scores.values())
    if best > 0:
        for school in STYLE_PRIORITY:
            if scores[school] == best:
                return school
    return CATEGORY_STYLE_FALLBACK.get(category, "value")


@dataclass(frozen=True)
class BuildSummary:
    nodes: int
    person_links: int
    org_links: int
    dropped_links: int
    skipped_orgs: int


def fail(message: str) -> "None":
    """Abort the build with a clear boundary-validation error."""
    print(f"[build_web_data] ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def require_columns(rows: list[dict[str, str]], cols: list[str], name: str) -> None:
    if not rows:
        fail(f"{name} is empty or missing")
    present = set(rows[0].keys())
    missing = [c for c in cols if c not in present]
    if missing:
        fail(f"{name} missing columns: {', '.join(missing)}")


def split_list(value: str) -> list[str]:
    """Split a ';'-delimited cell into trimmed, non-empty parts."""
    if not value:
        return []
    return [part.strip() for part in value.split(";") if part.strip()]


def normalize_region(raw: str) -> str:
    """Map a messy free-text region into one macro-region key."""
    if not raw or not raw.strip():
        return "other"
    # Take the first listed country/region (before '/' or ';').
    first = raw.replace("；", ";").split(";")[0].split("/")[0].strip().lower()
    table = {
        "united states": "us",
        "美国": "us",
        "美國": "us",
        "china": "china",
        "中国": "china",
        "中國": "china",
        "hong kong": "china",
        "taiwan": "asia",
        "united kingdom": "uk",
        "uk": "uk",
        "india": "india",
        "印度": "india",
        "japan": "asia",
        "singapore": "asia",
        "south korea": "asia",
        "norway": "europe",
        "挪威": "europe",
        "spain": "europe",
        "germany": "europe",
        "france": "europe",
        "switzerland": "europe",
        "netherlands": "europe",
        "sweden": "europe",
        "italy": "europe",
        "ireland": "europe",
    }
    return table.get(first, "other")


COUNTRY_CN = {
    "united states": "美国", "美国": "美国", "美國": "美国",
    "united kingdom": "英国", "uk": "英国",
    "china": "中国", "中国": "中国", "中國": "中国",
    "hong kong": "香港", "taiwan": "台湾",
    "india": "印度", "印度": "印度",
    "canada": "加拿大", "france": "法国", "australia": "澳大利亚",
    "germany": "德国", "singapore": "新加坡", "japan": "日本",
    "spain": "西班牙", "norway": "挪威", "挪威": "挪威",
    "switzerland": "瑞士", "south korea": "韩国", "south africa": "南非",
    "hungary": "匈牙利", "russia": "俄罗斯", "new zealand": "新西兰",
    "israel": "以色列", "brazil": "巴西", "sri lanka": "斯里兰卡",
    "romania": "罗马尼亚", "malaysia": "马来西亚", "italy": "意大利",
    "ireland": "爱尔兰", "global": "全球", "europe": "欧洲", "egypt": "埃及",
    "dubai": "迪拜", "belize": "伯利兹", "austria": "奥地利",
    "netherlands": "荷兰", "sweden": "瑞典",
}


def region_cn(raw: str) -> str:
    """Translate a free-text region into a Chinese display string."""
    if not raw or not raw.strip():
        return "未知"
    tokens = [t.strip() for t in raw.replace("；", ";").replace("/", ";").split(";") if t.strip()]
    out = [COUNTRY_CN.get(t.lower(), t) for t in tokens]
    seen: list[str] = []
    for name in out:
        if name not in seen:
            seen.append(name)
    return " / ".join(seen) or "未知"


def _has_cjk(text: str) -> bool:
    return any("一" <= ch <= "鿿" for ch in text)


def wiki_url(person_resources: list[dict[str, str]], name_zh: str, name_en: str) -> str:
    """Best encyclopedia link for an investor.

    Prefer a real Wikipedia *profile* resource; otherwise construct a Wikipedia
    article link from the name (Chinese Wikipedia when a Chinese name exists,
    English otherwise) so every investor has a working jump target.
    """
    profile_types = ("encyclopedia", "profile", "bio")
    wiki_res = [r for r in person_resources if "wikipedia.org" in (r.get("url") or "")]
    for r in wiki_res:
        rtype = r.get("type") or ""
        if any(rtype.startswith(p) or p in rtype for p in profile_types):
            return r["url"].strip()
    if name_zh and _has_cjk(name_zh):
        return "https://zh.wikipedia.org/wiki/" + quote(name_zh.strip())
    if name_en:
        return "https://en.wikipedia.org/wiki/" + quote(name_en.strip().replace(" ", "_"))
    return ""


CONFIDENCE_POINTS = {"high": 16.0, "medium": 8.0, "low": 0.0}
EVIDENCE_POINTS = {"medium": 1.0, "low": 0.5, "weak": 0.3}


def influence_weight(
    score: int,
    category: str,
    confidence: str,
    degree: int,
    claims: list[dict[str, str]],
) -> int:
    """Composite influence score (0..100) blending the available signals.

    No raw "influence" field exists, so we synthesize one from:
    documentation completeness, data confidence, the curated ``master`` flag,
    relationship degree (career/mentorship footprint), and performance evidence.
    Tuned so the canonical greats top out near 100 and obscure thin profiles
    stay low, giving clear weight contrast between and within peaks.
    """
    score_part = max(0.0, min(10.0, float(score))) / 10.0 * 28.0          # up to 28
    conf_part = CONFIDENCE_POINTS.get(confidence, 0.0)                     # up to 16
    master_part = 22.0 if category == "master" else 0.0                   # up to 22
    degree_part = min(degree, 20) / 20.0 * 20.0                           # up to 20
    weighted_claims = sum(EVIDENCE_POINTS.get(c.get("evidence", ""), 0.0) for c in claims)
    perf_part = min(weighted_claims, 8.0) / 8.0 * 14.0                    # up to 14
    total = score_part + conf_part + master_part + degree_part + perf_part
    return int(round(max(0.0, min(100.0, total))))


def radius_from_weight(weight: int) -> float:
    """Map influence weight (0..100) to a node radius; size == influence."""
    return round(R_MIN + max(0.0, min(100.0, float(weight))) / 100.0 * (R_MAX - R_MIN), 1)


def description_for(inv: dict[str, str]) -> str:
    for field in ("record_summary", "life_summary", "quote_or_principle"):
        text = (inv.get(field) or "").strip()
        if text:
            return text
    return inv.get("name_en", "")


def build_nodes(
    investors: list[dict[str, str]],
    completeness: dict[str, dict[str, str]],
    principles: dict[str, list[dict[str, str]]],
    claims: dict[str, list[dict[str, str]]],
    resources: dict[str, list[dict[str, str]]],
    degrees: dict[str, int],
    org_affiliations: dict[str, list[dict[str, str]]],
) -> tuple[list[dict], set[str]]:
    nodes: list[dict] = []
    ids: set[str] = set()
    for inv in investors:
        pid = inv.get("id", "").strip()
        if not pid:
            continue
        comp = completeness.get(pid, {})
        score = int(comp.get("completeness_score") or 0)
        category = inv.get("category", "").strip() or "retail_or_independent"
        confidence = inv.get("confidence", "").strip()
        region_key = normalize_region(inv.get("region", ""))
        style_tags = split_list(inv.get("style_tags", ""))
        style_key = classify_style(style_tags, category)
        person_claims = [
            {
                "text": c.get("claim_text", ""),
                "type": c.get("claim_type", ""),
                "evidence": c.get("evidence_strength", ""),
            }
            for c in claims.get(pid, [])
        ]
        degree = degrees.get(pid, 0)
        weight = influence_weight(score, category, confidence, degree, person_claims)
        person_resources = [
            {"title": r.get("title", ""), "type": r.get("type", ""), "url": r.get("url", "")}
            for r in resources.get(pid, [])
            if (r.get("url") or "").strip()
        ]
        node = {
            "id": pid,
            "cn": (inv.get("name_zh") or inv.get("name_en") or pid).strip(),
            "en": (inv.get("name_en") or "").strip(),
            "region": region_cn(inv.get("region", "")),
            "regionRaw": (inv.get("region") or "").strip(),
            "wiki": wiki_url(
                person_resources,
                (inv.get("name_zh") or "").strip(),
                (inv.get("name_en") or "").strip(),
            ),
            "org": (inv.get("primary_org") or "").strip(),
            "roles": split_list(inv.get("roles", "")),
            "tags": style_tags,
            "birth": (inv.get("birth_death") or "").strip(),
            "gStyle": style_key,
            "gCat": category,
            "gReg": region_key,
            "weight": weight,
            "degree": degree,
            "orgs": org_affiliations.get(pid, []),
            "r": radius_from_weight(weight),
            "d": description_for(inv),
            "tier": (comp.get("coverage_tier") or "thin").strip(),
            "score": score,
            "confidence": confidence,
            "quote": (inv.get("quote_or_principle") or "").strip(),
            "principles": [
                {"text": p.get("principle_text", ""), "type": p.get("principle_type", "")}
                for p in principles.get(pid, [])
            ],
            "claims": person_claims,
            "resources": person_resources,
        }
        nodes.append(node)
        ids.add(pid)
    return nodes, ids


def build_links(
    edges: list[dict[str, str]], node_ids: set[str]
) -> tuple[list[dict], "BuildSummary"]:
    """Return person-person + shared-org links plus per-type counts."""
    links: list[dict] = []
    seen: set[tuple[str, str, int]] = set()
    dropped = 0

    def add_link(a: str, b: str, ltype: int, via: str = "") -> bool:
        if a == b:
            return False
        key = (min(a, b), max(a, b), ltype)
        if key in seen:
            return False
        seen.add(key)
        link = {"source": a, "target": b, "type": ltype}
        if via:
            link["via"] = via
        links.append(link)
        return True

    person_links = 0
    for edge in edges:
        relation = edge.get("relation", "").strip()
        source = edge.get("source_id", "").strip()
        target = edge.get("target_id", "").strip()
        ltype = RELATION_LINK_TYPE.get(relation)
        if ltype is None:
            continue
        if source not in node_ids or target not in node_ids:
            # MENTORED_NETWORK / COFOUNDED may point at an org -> not a person link.
            dropped += 1
            continue
        if add_link(source, target, ltype):
            person_links += 1

    # Shared-organization inference.
    org_members: dict[str, dict[str, list[str]]] = defaultdict(lambda: {"people": [], "label": []})
    for edge in edges:
        if edge.get("relation", "").strip() not in SHARED_ORG_RELATIONS:
            continue
        source = edge.get("source_id", "").strip()
        target = edge.get("target_id", "").strip()
        if source not in node_ids or target in node_ids:
            # Only person -> organization edges feed the shared-affiliation graph.
            continue
        bucket = org_members[target]
        if source not in bucket["people"]:
            bucket["people"].append(source)
        label = edge.get("target_label", "").strip()
        if label and not bucket["label"]:
            bucket["label"].append(label)

    org_links = 0
    skipped_orgs = 0
    for org_id, bucket in org_members.items():
        people = bucket["people"]
        if len(people) < 2:
            continue
        if len(people) > SHARED_ORG_MAX_PEOPLE:
            skipped_orgs += 1
            continue
        via = bucket["label"][0] if bucket["label"] else org_id
        for i in range(len(people)):
            for j in range(i + 1, len(people)):
                if add_link(people[i], people[j], 2, via):
                    org_links += 1

    summary = BuildSummary(
        nodes=0,
        person_links=person_links,
        org_links=org_links,
        dropped_links=dropped,
        skipped_orgs=skipped_orgs,
    )
    return links, summary


def build_dashboard(
    nodes: list[dict],
    completeness: list[dict[str, str]],
    followups: list[dict[str, str]],
    resources_rows: list[dict[str, str]],
    principles_rows: list[dict[str, str]],
    claims_rows: list[dict[str, str]],
    edges_count: int,
) -> dict:
    tiers = Counter(row.get("coverage_tier", "") for row in completeness)
    categories = Counter(n["gCat"] for n in nodes)
    histogram = Counter(int(row.get("completeness_score") or 0) for row in completeness)
    priorities = Counter(row.get("priority", "") for row in followups)
    actions = Counter(row.get("next_action", "") for row in followups)
    resource_types = Counter(row.get("type", "") for row in resources_rows)

    def histogram_pairs() -> list[list[int]]:
        return [[score, histogram[score]] for score in sorted(histogram)]

    return {
        "coverageTiers": {k: tiers[k] for k in ("strong", "usable", "thin")},
        "categories": [[CATEGORY_PEAKS.get(k, (k,))[0], v] for k, v in categories.most_common()],
        "completenessHistogram": histogram_pairs(),
        "followupPriorities": dict(priorities),
        "followupActions": dict(actions),
        "resourceTypes": [[k, v] for k, v in resource_types.most_common(12)],
        "totals": {
            "investors": len(nodes),
            "resources": len(resources_rows),
            "edges": edges_count,
            "principles": len(principles_rows),
            "claims": len(claims_rows),
        },
    }


def group_by_person(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row.get("person_id", "").strip()].append(row)
    return grouped


def peaks_payload(table: dict[str, tuple[str, float, float]]) -> dict[str, dict]:
    return {key: {"name": name, "x": x, "y": y} for key, (name, x, y) in table.items()}


def main() -> None:
    investors = read_tsv(ROOT / "investors.tsv")
    completeness_rows = read_tsv(ROOT / "investor_profile_completeness.tsv")
    principles_rows = read_tsv(ROOT / "investor_principles.tsv")
    claims_rows = read_tsv(ROOT / "investor_performance_claims.tsv")
    resources_rows = read_tsv(ROOT / "resources.tsv")
    edges = read_tsv(ROOT / "edges.tsv")
    followups = read_tsv(ROOT / "investor_followup_tasks.tsv")

    require_columns(investors, ["id", "name_zh", "name_en", "category", "region"], "investors.tsv")
    require_columns(completeness_rows, ["person_id", "completeness_score", "coverage_tier"], "completeness")
    require_columns(edges, ["source_id", "relation", "target_id"], "edges.tsv")

    completeness = {row.get("person_id", "").strip(): row for row in completeness_rows}
    principles = group_by_person(principles_rows)
    claims = group_by_person(claims_rows)
    resources = group_by_person(resources_rows)

    # Relationship degree: how many edges touch each investor (career/mentorship
    # footprint), counting both directions among formal investor ids.
    investor_ids = {inv.get("id", "").strip() for inv in investors if inv.get("id", "").strip()}
    degrees: dict[str, int] = defaultdict(int)
    org_affiliations: dict[str, list[dict[str, str]]] = defaultdict(list)
    for edge in edges:
        src = edge.get("source_id", "").strip()
        tgt = edge.get("target_id", "").strip()
        rel = edge.get("relation", "").strip()
        if src in investor_ids:
            degrees[src] += 1
        if tgt in investor_ids:
            degrees[tgt] += 1
        # 人 → 机构（target 不是投资人）关系，供面板机构关系图使用。
        if src in investor_ids and tgt not in investor_ids and rel in ORG_REL_CN:
            name = (edge.get("target_label") or tgt).strip()
            if name and not any(o["name"] == name for o in org_affiliations[src]):
                org_affiliations[src].append({"name": name, "rel": ORG_REL_CN[rel]})

    nodes, node_ids = build_nodes(
        investors, completeness, principles, claims, resources, degrees, org_affiliations
    )
    if not nodes:
        fail("no investor nodes produced")

    links, summary = build_links(edges, node_ids)

    dashboard = build_dashboard(
        nodes, completeness_rows, followups, resources_rows, principles_rows, claims_rows, len(edges)
    )

    name_cn = {n["id"]: n["cn"] for n in nodes}

    def person_name(row: dict[str, str]) -> str:
        return name_cn.get(row.get("person_id", "").strip(), row.get("name_en", ""))

    principles_index = [
        {
            "person": person_name(row),
            "category": row.get("category", ""),
            "type": row.get("principle_type", ""),
            "text": row.get("principle_text", ""),
            "status": row.get("source_status", ""),
            "pid": row.get("person_id", ""),
        }
        for row in principles_rows
        if (row.get("principle_text") or "").strip()
    ]
    claims_index = [
        {
            "person": person_name(row),
            "category": row.get("category", ""),
            "type": row.get("claim_type", ""),
            "text": row.get("claim_text", ""),
            "evidence": row.get("evidence_strength", ""),
            "pid": row.get("person_id", ""),
        }
        for row in claims_rows
        if (row.get("claim_text") or "").strip()
    ]

    payload = {
        "nodes": nodes,
        "links": links,
        "peaksByStyle": peaks_payload(STYLE_PEAKS),
        "dashboard": dashboard,
        "principlesIndex": principles_index,
        "claimsIndex": claims_index,
    }

    WEB_DIR.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    OUT_FILE.write_text(f"window.KG = {body};\n", encoding="utf-8")

    print(f"[build_web_data] wrote {OUT_FILE.relative_to(ROOT)}")
    print(f"  nodes              : {len(nodes)}")
    print(f"  person-person links: {summary.person_links}")
    print(f"  shared-org links   : {summary.org_links}")
    print(f"  total links        : {len(links)}")
    print(f"  dropped (non-person target): {summary.dropped_links}")
    print(f"  skipped orgs (> {SHARED_ORG_MAX_PEOPLE} people): {summary.skipped_orgs}")
    print(f"  principles index   : {len(principles_index)}")
    print(f"  claims index       : {len(claims_index)}")


if __name__ == "__main__":
    main()
