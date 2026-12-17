#!/usr/bin/env python3
"""Generate responsibility-domain coverage ledger (knowledge/coverage.json)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import extract  # noqa: E402
import okf  # noqa: E402


def build_coverage(
    *,
    knowledge_dir: Path | None = None,
    config_dir: Path | None = None,
) -> dict[str, Any]:
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    cfg = common.load_domains_config(config_dir)
    configured_domains = sorted((cfg.get("domains") or {}).keys())

    l1_items = []
    gpath = okf.resolve_pack_path(kdir / "global")
    if gpath is not None:
        l1_items = list(okf.load_knowledge_pack(gpath).get("items") or [])

    l3_by_domain: dict[str, int] = {}
    fdir = kdir / "files"
    if fdir.is_dir():
        for fp in okf.iter_l3_pack_paths(fdir):
            doc = okf.load_knowledge_pack(fp)
            default_dom = str(doc.get("domain") or "unassigned")
            for item in doc.get("items") or []:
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

    for dom in configured_domains:
        ev = extract.load_evidence(kdir / "evidence" / f"{dom}.jsonl")
        ev_ids = {str(row.get("id")) for row in ev if row.get("id")}
        total_ev += len(ev)
        unique_commits.update(sha[:10] for row in ev for sha in row.get("commits", []))
        commit_only += sum(row.get("source_quality") == "commit_only" for row in ev)
        dk_path = okf.resolve_pack_path(kdir / "domains" / dom)
        l2_count = 0
        test_recipe_count = 0
        synthesized_ids: set[str] = set()
        if dk_path is not None:
            doc = okf.load_knowledge_pack(dk_path)
            l2_count = len(doc.get("items") or [])
            test_recipe_count = len(doc.get("test_recipes") or [])
            test_recipes += test_recipe_count
            exclusions += len(doc.get("exclusions") or [])
            synthesized_ids = set(doc.get("evidence_ids") or []) & ev_ids
        total_l2 += l2_count
        l3_count = l3_by_domain.get(dom, 0)
        unsynthesized_count = len(ev_ids - synthesized_ids)
        needs_resynth = unsynthesized_count >= 5
        if needs_resynth:
            resynthesis_needed.append(dom)
        per_domain[dom] = {
            "evidence_records": len(ev),
            "synthesized_evidence_records": len(synthesized_ids),
            "unsynthesized_evidence_records": unsynthesized_count,
            "needs_resynthesis": needs_resynth,
            "L2_domain_items": l2_count,
            "L2_test_recipes": test_recipe_count,
            "L3_file_items": l3_count,
        }
        if l2_count == 0 and l3_count == 0:
            empty_domains.append(dom)

    return {
        "schema_version": 1,
        "totals": {
            "evidence_records": total_ev,
            "unique_commits": len(unique_commits),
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
