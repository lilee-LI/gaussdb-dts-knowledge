#!/usr/bin/env python3
"""Stage 2.5: Reusability triage, cross-domain defect-pattern clustering, and L2 -> L1 auto-promotion.

Prevents overfitting by enforcing hard reusability gates before synthesis:
1. Non-reusable commits (typos, code style, codecheck, isolated 1-off mistakes) are rejected.
2. Reusable patterns with support < min_support (e.g., 1 incident) stay in `incubator.json`
   until corroborated by an independent second incident.
3. Reusable patterns with support >= min_support in ONE domain qualify for L2 Domain Knowledge.
4. Reusable patterns appearing across >= promote_to_l1_min_domains (default 2) distinct domains
   are AUTOMATICALLY PROMOTED to L1 Global Knowledge.
5. L3 File Knowledge requires >= min_support_l3 independent incidents on the same source file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import extract  # noqa: E402


def load_patterns_config(config_dir: Path | None = None) -> dict[str, Any]:
    cfg_path = (config_dir or common.CONFIG_DIR) / "patterns.json"
    return common.load_json(cfg_path)


def _is_non_reusable_subject(title: str, cfg: dict[str, Any]) -> str | None:
    for pat in cfg.get("non_reusable_subject_patterns") or []:
        if re.search(pat, title or "", re.IGNORECASE):
            return f"non_reusable_subject:{pat}"
    return None


def classify_incident(record: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    """Deterministically classify an incident record into a canonical pattern or non-reusable bucket."""
    title = str(record.get("title") or "")
    rej = _is_non_reusable_subject(title, cfg)
    if rej:
        return {"reusable": False, "reason": rej, "pattern_key": None, "matched_signals": []}

    haystack = "\n".join([
        title,
        str(record.get("symptom") or ""),
        str(record.get("trigger_conditions") or ""),
        str(record.get("dev_rca") or ""),
        " ".join(record.get("files") or []),
        " ".join(record.get("functions") or []),
        " ".join(record.get("symbols") or []),
        str(record.get("diff_excerpt") or ""),
    ])
    hay_lower = haystack.lower()

    best_key: str | None = None
    best_hits: list[str] = []
    for pkey, pspec in (cfg.get("patterns") or {}).items():
        hits: list[str] = []
        for kw in pspec.get("signal_keywords") or []:
            if not kw:
                continue
            if kw.isascii() and len(kw) <= 5:
                if re.search(rf"\b{re.escape(kw)}\b", haystack):
                    hits.append(kw)
            else:
                if kw.lower() in hay_lower:
                    hits.append(kw)
        if len(hits) > len(best_hits):
            best_key = pkey
            best_hits = hits

    if not best_key or len(best_hits) < 1:
        return {
            "reusable": False,
            "reason": "no_reusable_architectural_signal",
            "pattern_key": None,
            "matched_signals": [],
        }

    return {
        "reusable": True,
        "reason": "",
        "pattern_key": best_key,
        "matched_signals": sorted(set(best_hits)),
    }


def build_clusters(
    *,
    knowledge_dir: Path | None = None,
    config_dir: Path | None = None,
    domains: list[str] | None = None,
    exclude_incident_ids: set[str] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Cluster evidence across domains, filter non-reusable noise, and auto-promote L2 -> L1."""
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    cfg = load_patterns_config(config_dir)
    min_l2 = int(cfg.get("min_support_l2") or 2)
    min_l3 = int(cfg.get("min_support_l3") or 2)
    promote_domains = int(cfg.get("promote_to_l1_min_domains") or 2)
    excluded_ids = set(exclude_incident_ids or set())

    ev_dir = kdir / "evidence"
    ev_files = sorted(ev_dir.glob("*.jsonl")) if ev_dir.is_dir() else []
    if domains:
        allowed_doms = set(domains)
        ev_files = [p for p in ev_files if p.stem in allowed_doms]

    all_rows: list[dict[str, Any]] = []
    for p in ev_files:
        for row in extract.load_evidence(p):
            if str(row.get("id")) in excluded_ids:
                continue
            row_copy = dict(row)
            row_copy.setdefault("domain", p.stem)
            all_rows.append(row_copy)

    rejected: list[dict[str, Any]] = []
    by_pattern: dict[str, list[dict[str, Any]]] = {}
    by_file: dict[str, list[dict[str, Any]]] = {}

    for row in all_rows:
        cls = classify_incident(row, cfg)
        if not cls["reusable"]:
            rejected.append({
                "id": row["id"],
                "domain": row["domain"],
                "commit": (row.get("commits") or [""])[0],
                "title": row.get("title", ""),
                "reason": cls["reason"],
            })
            continue
        enriched = {
            "id": row["id"],
            "domain": row["domain"],
            "commit": (row.get("commits") or [""])[0],
            "commit_date": row.get("commit_date", ""),
            "title": row.get("title", ""),
            "files": row.get("files") or [],
            "functions": row.get("functions") or [],
            "pattern_key": cls["pattern_key"],
            "matched_signals": cls["matched_signals"],
        }
        by_pattern.setdefault(cls["pattern_key"], []).append(enriched)
        primary_file = (row.get("files") or [""])[0]
        if primary_file:
            by_file.setdefault(primary_file, []).append(enriched)

    promoted_l1: list[dict[str, Any]] = []
    qualified_l2: dict[str, list[dict[str, Any]]] = {}
    incubating: list[dict[str, Any]] = []

    patterns_meta = cfg.get("patterns") or {}
    for pkey in sorted(by_pattern.keys()):
        members = sorted(by_pattern[pkey], key=lambda x: (x["commit_date"], x["id"]))
        distinct_commits = sorted({m["commit"] for m in members if m["commit"]})
        distinct_domains = sorted({m["domain"] for m in members})
        distinct_funcs = sorted({fn for m in members for fn in (m.get("functions") or []) if fn})
        pmeta = patterns_meta.get(pkey) or {}

        cluster_obj = {
            "pattern_key": pkey,
            "name": pmeta.get("name", pkey),
            "description": pmeta.get("description", ""),
            "support_count": len(distinct_commits),
            "incident_count": len(members),
            "domains": distinct_domains,
            "distinct_functions": distinct_funcs[:20],
            "incident_ids": [m["id"] for m in members],
            "commits": distinct_commits,
            "members": members,
        }

        if len(distinct_commits) < min_l2:
            cluster_obj["status"] = "incubating"
            cluster_obj["reason"] = f"support {len(distinct_commits)} < {min_l2}"
            incubating.append(cluster_obj)
        elif len(distinct_domains) >= promote_domains:
            cluster_obj["status"] = "promoted_L1"
            cluster_obj["promotion_reason"] = (
                f"Cross-domain recurrence across {len(distinct_domains)} domains ({', '.join(distinct_domains)}) "
                f"with {len(distinct_commits)} independent commits"
            )
            promoted_l1.append(cluster_obj)
        else:
            dom = distinct_domains[0]
            cluster_obj["status"] = "qualified_L2"
            qualified_l2.setdefault(dom, []).append(cluster_obj)

    qualified_l3: list[dict[str, Any]] = []
    for fpath in sorted(by_file.keys()):
        fmembers = sorted(by_file[fpath], key=lambda x: (x["commit_date"], x["id"]))
        distinct_commits = sorted({m["commit"] for m in fmembers if m["commit"]})
        if len(distinct_commits) < min_l3:
            continue
        distinct_domains = sorted({m["domain"] for m in fmembers})
        distinct_patterns = sorted({m["pattern_key"] for m in fmembers})
        qualified_l3.append({
            "file": fpath,
            "domains": distinct_domains,
            "pattern_keys": distinct_patterns,
            "support_count": len(distinct_commits),
            "incident_ids": [m["id"] for m in fmembers],
            "commits": distinct_commits,
        })

    clusters_doc = {
        "schema_version": 2,
        "thresholds": {
            "min_support_l2": min_l2,
            "min_support_l3": min_l3,
            "promote_to_l1_min_domains": promote_domains,
        },
        "summary": {
            "total_incidents_scanned": len(all_rows),
            "rejected_non_reusable": len(rejected),
            "incubating_clusters": len(incubating),
            "promoted_L1_clusters": len(promoted_l1),
            "qualified_L2_clusters": sum(len(v) for v in qualified_l2.values()),
            "qualified_L3_files": len(qualified_l3),
        },
        "promoted_L1": promoted_l1,
        "qualified_L2": qualified_l2,
        "qualified_L3": qualified_l3,
        "rejected_incidents": rejected,
    }
    incubator_doc = {
        "schema_version": 2,
        "note": "Single-incident reusable patterns awaiting a second independent DTS before synthesis.",
        "count": len(incubating),
        "clusters": incubating,
    }
    return clusters_doc, incubator_doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cluster DTS evidence, reject non-reusable noise, and auto-promote L2 -> L1.")
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--config-dir", type=Path, default=None)
    parser.add_argument("--domain", action="append", default=[], help="Optional domain(s) to include (default: all)")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    kdir = args.knowledge_dir or common.KNOWLEDGE_DIR
    clusters_doc, incubator_doc = build_clusters(
        knowledge_dir=kdir,
        config_dir=args.config_dir,
        domains=args.domain or None,
    )
    out_path = args.out or (kdir / "clusters.json")
    common.atomic_write_json(out_path, clusters_doc)
    common.atomic_write_json(kdir / "incubator.json", incubator_doc)
    print(json.dumps({
        "out": str(out_path),
        "summary": clusters_doc["summary"],
        "promoted_L1": [
            {"pattern_key": c["pattern_key"], "domains": c["domains"], "support": c["support_count"]}
            for c in clusters_doc["promoted_L1"]
        ],
        "qualified_L2": {
            dom: [{"pattern_key": c["pattern_key"], "support": c["support_count"]} for c in clist]
            for dom, clist in clusters_doc["qualified_L2"].items()
        },
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
