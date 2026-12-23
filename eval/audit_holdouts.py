"""Prepare auditable, module-aligned holdouts without modifying the original splits."""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import collect
import common
import extract
import incidents


def prepare_holdouts(knowledge: Path, config: Path, dest: Path, previous: list[Path]) -> dict:
    cfg = common.load_domains_config(config)
    known = collect.load_exclude_commits([config / "excluded_commits.txt"])
    for path in previous:
        doc = common.load_json(path)
        known.update(c["commit"][:10] for key in ("holdout_cases", "post_fix_negatives")
                     for c in doc.get(key, []))
    rows = [r for p in sorted((knowledge / "evidence").glob("*.jsonl")) for r in extract.load_evidence(p)]
    trained = {sha[:10] for r in rows for sha in r["commits"]}
    sources = sorted((knowledge / "splits").glob("*.json"))
    for path in sources:
        trained.update(t["commit"][:10] for t in common.load_json(path)["train"])
    joined = [dict(r, id=f"evidence-{n}") for n, r in enumerate(rows)]
    for path in sources:
        for n, r in enumerate(common.load_json(path)["train"]):
            joined.append(dict(r, id=f"train-{path.stem}-{n}"))
    training_count = len(joined)
    for path in sources:
        for n, r in enumerate(common.load_json(path)["holdout"]):
            joined.append(dict(r, id=f"holdout-{path.stem}-{n}"))
    keys = incidents.identities(joined)
    train_groups = {keys[r["id"]] for r in joined[:training_count]}
    known_groups = {keys[r["id"]] for r in joined if any(c[:10] in known for c in incidents.commits(r))}
    used_groups = set()
    used = set()
    report = {"training_records": len(rows), "training_commits": len(trained), "domains": {},
              "previous_reports": [p.name for p in previous], "known_commits": len(known),
              "identity": "Linked ticket, duplicate, MR and supplied patch identities. No semantic disjointness claim."}
    for path in sources:
        split = common.load_json(path)
        domain = split["domain"]
        if (dest / path.name).resolve() == path.resolve():
            raise ValueError("Preserve the original split: provide a distinct output directory")
        excluded, retargeted, retained = [], [], []
        for n, row in enumerate(split["holdout"]):
            group = keys[f"holdout-{path.stem}-{n}"]
            sha = row["commit"][:10]
            ordered = collect.order_domain_files(row["files"], domain, cfg)
            if sha in trained or group in train_groups:
                reason = "training_overlap"
            elif sha in known or group in known_groups:
                reason = "known_from_previous_eval"
            elif sha in used or group in used_groups:
                reason = "already_counted"
            elif row["commit_date"] < split["cutoff_date"]:
                reason = "before_cutoff"
            elif not ordered:
                reason = "no_in_domain_file"
            else:
                if ordered[0] != row["files"][0]:
                    retargeted.append({"commit": sha, "from": row["files"][0], "to": ordered[0]})
                retained.append(dict(row, files=ordered))
                used.add(sha)
                used_groups.add(group)
                continue
            excluded.append({"commit": sha, "reason": reason})
        detail = {"original": len(split["holdout"]), "retained": len(retained), "excluded": excluded,
                  "retargeted": retargeted, "source_sha256": common.sha256_text(path.read_text(encoding="utf-8"))}
        report["domains"][domain] = detail
        split["holdout"] = retained
        split["counts"]["holdout"] = len(retained)
        split.setdefault("provenance", {})["holdout_audit"] = detail
        common.atomic_write_json(dest / path.name, split)
    report["distinct_holdouts"] = len(used)
    report["overlap_with_train_or_previous"] = sorted(used & (trained | known))
    common.atomic_write_json(dest / "audit.json", report)
    return report


def audit_report(report_path: Path, dest: Path) -> dict:
    """Distinguish a repeated case or a wrong module from a genuinely untested case."""
    report = common.load_json(report_path)
    selected = common.load_json(dest / (report["domain"] + ".json"))
    cases = {r["commit"][:10]:r["files"] for r in selected["holdout"]}
    cfg = common.load_domains_config()
    rows, seen = [], set()
    for c in report["holdout_cases"]:
        sha = c["commit"][:10]
        if sha in seen or sha not in cases:
            status = "repeated_or_excluded"
        elif c["file"] not in cases[sha] or report["domain"] not in common.matching_domains([c["file"]], cfg):
            status = "wrong_target_file"
        else:
            status = "eligible"
        seen.add(sha)
        rows.append({"commit": sha, "target": c["file"], "status": status})
    return {"report": report_path.name, "counts": dict(collections.Counter(r["status"] for r in rows)), "cases": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knowledge-dir", type=Path, default=common.KNOWLEDGE_DIR)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--previous", type=Path, action="append", default=[])
    parser.add_argument("--check-report", type=Path, action="append", default=[])
    args = parser.parse_args()
    dest = args.out_dir or args.knowledge_dir / "audited_splits"
    rep = prepare_holdouts(args.knowledge_dir, common.CONFIG_DIR, dest, args.previous)
    if args.check_report:
        rep["checked_reports"] = [audit_report(p, dest) for p in args.check_report]
        common.atomic_write_json(dest / "audit.json", rep)
    print(json.dumps(rep, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
