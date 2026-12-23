#!/usr/bin/env python3
"""Generate responsibility-domain coverage ledger (knowledge/coverage.json)."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import incidents  # noqa: E402
import cluster  # noqa: E402
import okf  # noqa: E402


def build_coverage(
    *,
    knowledge_dir: Path | None = None,
    config_dir: Path | None = None,
    min_delta: int = 5,
    pool=None,
) -> dict[str, Any]:
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    cfg = common.load_domains_config(config_dir)
    raw, usable, _ = pool if pool is not None else cluster.load_pool(kdir, config_dir)
    by_dom, by_usable = defaultdict(list), defaultdict(list)
    for r in raw:
        by_dom[r["domain"]].append(r)
    for r in usable:
        by_usable[r["domain"]].append(r)
    configured_domains = sorted(set(cfg.get("domains", {})) | set(by_dom))

    state_path = kdir / "learning_state.json"
    state = common.load_json(state_path) if state_path.is_file() else {}
    acknowledged = {**state.get("baseline_hashes", {}), **state.get("processed", {})}
    l1_items = []
    gpath = okf.resolve_pack_path(kdir / "global")
    if gpath is not None:
        l1_items = list(okf.load_knowledge_pack(gpath).get("items") or [])

    cited = {eid for it in l1_items for eid in it.get("evidence", [])}
    l3_by_domain: dict[str, int] = {}
    fdir = kdir / "files"
    if fdir.is_dir():
        for fp in okf.iter_l3_pack_paths(fdir):
            doc = okf.load_knowledge_pack(fp)
            default_dom = str(doc.get("domain") or "unassigned")
            for item in doc.get("items") or []:
                cited.update(item.get("evidence", []))
                dom = str(item.get("source_domain") or default_dom)
                l3_by_domain[dom] = l3_by_domain.get(dom, 0) + 1

    per_domain: dict[str, Any] = {}
    empty_domains: list[str] = []
    resynthesis_needed: list[str] = []
    total_ev = 0
    total_l2 = 0
    total_l3 = sum(l3_by_domain.values())
    unique_commits: set[str] = set()
    commit_only = 0
    test_recipes = 0
    exclusions = 0

    packs = {}
    for dom in configured_domains:
        path = okf.resolve_pack_path(kdir / "domains" / dom)
        if path is not None:
            packs[dom] = okf.load_knowledge_pack(path)
            for section in ("items", "test_recipes", "exclusions"):
                for item in packs[dom].get(section, []):
                    cited.update(item.get("evidence", []))
    for dom in configured_domains:
        ev = by_dom[dom]
        doc = packs.get(dom, {})
        ev_ids = {str(row.get("id")) for row in ev if row.get("id")}
        total_ev += len(ev)
        unique_commits.update(sha[:10] for row in ev for sha in row.get("commits", []))
        commit_only += sum(row.get("source_quality") == "commit_only" for row in ev)
        l2_count = 0
        test_recipe_count = 0
        synthesized_ids: set[str] = set()
        if doc:
            l2_count = len(doc.get("items") or [])
            test_recipe_count = len(doc.get("test_recipes") or [])
            test_recipes += test_recipe_count
            exclusions += len(doc.get("exclusions") or [])
            synthesized_ids = set(doc.get("evidence_ids") or []) & ev_ids
        total_l2 += l2_count
        l3_count = l3_by_domain.get(dom, 0)
        usable_ids = {r["id"] for r in by_usable[dom]}
        if state.get("patterns") or "baseline_hashes" in state:
            synthesized_ids = {r["id"] for r in by_usable[dom]
                               if state.get("processed", {}).get(r["id"]) == incidents.digest(r)}
            pending = {r["incident_id"] for r in by_usable[dom] if acknowledged.get(r["id"]) != incidents.digest(r)}
        else:
            pending = incidents.evidence_delta(by_usable[dom], doc)
        unsynthesized_count = len(usable_ids - synthesized_ids)
        needs_resynth = len(pending) >= min_delta
        if needs_resynth:
            resynthesis_needed.append(dom)
        per_domain[dom] = {
            "evidence_records": len(ev),
            "cited_evidence_records": len(ev_ids & cited),
            "synthesized_evidence_records": len(usable_ids & synthesized_ids),
            "rejected_records": len(ev_ids - usable_ids),
            "learnable_incidents": len({r["incident_id"] for r in by_usable[dom]}),
            "pending_incidents": len(pending),
            "unclassified_records": sum(r["triage"] == "discovery" for r in by_usable[dom]),
            "unsynthesized_evidence_records": unsynthesized_count,
            "needs_resynthesis": needs_resynth,
            "L2_domain_items": l2_count,
            "L2_test_recipes": test_recipe_count,
            "L3_file_items": l3_count,
        }
        if l2_count == 0 and l3_count == 0:
            empty_domains.append(dom)

    return {
        "schema_version": 5,
        "totals": {
            "evidence_records": total_ev,
            "cited_evidence_records": sum(r["id"] in cited for r in raw),
            "cited_independent_incidents": len({r["incident_id"] for r in usable if r["id"] in cited}),
            "fully_processed_records": sum(d["synthesized_evidence_records"] for d in per_domain.values()),
            "unique_commits": len(unique_commits),
            "independent_incidents": len({r["incident_id"] for r in usable}),
            "commit_only_records": commit_only,
            "L2_test_recipes": test_recipes,
            "exclusions": exclusions,
            "L1_global_items": len(l1_items),
            "L2_domain_items": total_l2,
            "L3_file_items": total_l3,
        },
        "domains": per_domain,
        "empty_domains": empty_domains,
        "resynthesis_needed": resynthesis_needed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build knowledge/coverage.json ledger.")
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    kdir = args.knowledge_dir or common.KNOWLEDGE_DIR
    cov = build_coverage(knowledge_dir=kdir)
    out = args.out or (kdir / "coverage.json")
    common.atomic_write_json(out, cov)
    print(json.dumps(cov, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
