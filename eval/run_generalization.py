#!/usr/bin/env python3
"""Generalization & Bug-Detection Evaluator for v2 Anti-Overfitting DTS Knowledge.

Tests TWO decisive empirical questions on a real repo (e.g. openGauss-server):
1. Sibling Generalization (Partial-DTS -> Unseen Sibling Bug):
   Split reusable defect clusters by commit_date into early TRAIN incidents and later
   UNSEEN SIBLING commits (touching DIFFERENT functions/files). Distill generalized
   rules ONLY from the early TRAIN subset, then run paired A (bare) / B (generalized
   rule) / C (placebo) + post-fix negatives on the UNSEEN SIBLING commits.
   -> Proves whether extracted knowledge generalizes instead of overfitting!
2. Full v2 OKF Knowledge Bug-Detection:
   Evaluate the full v2 L1 (cross-domain auto-promoted) + L2 + L3 OKF knowledge pack
   on historical bugs across domains (including cross-domain transfer).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "runtime"))
sys.path.insert(0, str(ROOT / "eval"))

import cluster  # noqa: E402
import common  # noqa: E402
import extract  # noqa: E402
import router  # noqa: E402
import run_ab  # noqa: E402
import synthesize  # noqa: E402


SIBLING_SYNTH_PROMPT = """You are a senior GaussDB/openGauss kernel architect.
Below are {train_count} EARLY historical bugfix records belonging to defect pattern `{pattern_key}` ({pattern_name}).
Distill ONE highly generalizable, reusable architectural rule (NOT bound to these specific functions!) that will help a code reviewer detect FUTURE UNSEEN SIBLING BUGS of the same defect class in DIFFERENT functions or modules.

HARD RULES:
1. Abstract the GaussDB/openGauss architectural invariant and exact `trigger_pattern` (code-operation pattern) so it transfers to unseen functions.
2. Put the historical functions ONLY in `examples` (illustrative only).
3. Include a crisp `negative_control` so valid code is not flagged.
4. Cite >= 2 incident IDs from the input in `evidence`.

Return ONLY a single valid JSON object:
{{
  "rule": {{
    "id": "GEN-{tag}-001",
    "pattern_key": "{pattern_key}",
    "title": "concise Chinese title",
    "trigger_pattern": "what code operation in ANY unseen function triggers this check",
    "invariant": "1-2 crisp Chinese sentences of the generalizable contract",
    "dev_check": "actionable checklist for any unseen function matching trigger_pattern",
    "negative_control": "what looks similar but is valid",
    "examples": "historical functions as illustrative examples only",
    "evidence": ["DTS-..."]
  }}
}}

=== EARLY TRAIN INCIDENTS ({pattern_key}) ===
{records_block}
"""


def _render_single_rule_context(rule: dict[str, Any]) -> str:
    lines = [
        f"## GaussDB Repo-Specific Generalized Knowledge (pattern={rule.get('pattern_key', '')}, mode=dev)",
        "Only apply items verified against the actual code below; respect negative controls to avoid false positives.",
        "",
        "### Generalized Architectural Rule (Transferred from Earlier DTS Incidents)",
        f"- [{rule['id']}] {rule['title']}: {rule['invariant']}",
    ]
    if rule.get("trigger_pattern"):
        lines.append(f"  When to apply (generalizable trigger): {rule['trigger_pattern']}")
    if rule.get("dev_check"):
        lines.append(f"  Check: {rule['dev_check']}")
    if rule.get("negative_control"):
        lines.append(f"  Valid/Exception: {rule['negative_control']}")
    if rule.get("examples"):
        lines.append(f"  Historical examples (illustrative only; applies to all similar code): {rule['examples']}")
    return "\n".join(lines)


def select_sibling_split(
    cluster_obj: dict[str, Any],
    ev_index: dict[str, dict[str, Any]],
    *,
    train_size: int = 3,
    test_size: int = 2,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split a cluster chronologically into early train incidents and unseen sibling commits in DIFFERENT functions."""
    members = sorted(cluster_obj["members"], key=lambda m: (m["commit_date"], m["id"]))
    train: list[dict[str, Any]] = []
    train_commits: set[str] = set()
    train_funcs: set[str] = set()

    for m in members:
        rec = ev_index.get(m["id"])
        if not rec or not m.get("commit") or m.get("incident_id", m["commit"]) in train_commits:
            continue
        if len(train) < train_size:
            train.append(rec)
            train_commits.add(m.get("incident_id", m["commit"]))
            train_funcs.update(fn.lower() for fn in (rec.get("functions") or []) if fn)

    siblings: list[dict[str, Any]] = []
    seen_test_commits: set[str] = set()
    # Prefer unseen sibling commits touching DIFFERENT functions (true generalization test!)
    for m in reversed(members):
        rec = ev_index.get(m["id"])
        if not rec or not m.get("commit") or m.get("incident_id", m["commit"]) in train_commits or m.get("incident_id", m["commit"]) in seen_test_commits:
            continue
        rec_funcs = {fn.lower() for fn in (rec.get("functions") or []) if fn}
        if rec_funcs and (rec_funcs & train_funcs):
            continue
        if not rec.get("files"):
            continue
        siblings.append(rec)
        seen_test_commits.add(m.get("incident_id", m["commit"]))
        if len(siblings) >= test_size:
            break

    return train, siblings


def run_sibling_generalization_eval(
    *,
    repo: Path,
    knowledge_dir: Path | None = None,
    pattern_keys: list[str] | None = None,
    k: int = 2,
    train_size: int = 3,
    test_size: int = 2,
    runner: str | None = None,
    model: str | None = None,
    max_workers: int = 3,
) -> dict[str, Any]:
    """Run Partial-DTS -> Unseen Sibling Bug generalization A/B/C evaluation."""
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    stoplist = common.load_symbol_stoplist()
    clusters_doc, _ = cluster.build_clusters(knowledge_dir=kdir)

    ev_index: dict[str, dict[str, Any]] = {}
    for p in sorted((kdir / "evidence").glob("*.jsonl")):
        for row in extract.load_evidence(p):
            ev_index[str(row["id"])] = row

    all_clusters: list[dict[str, Any]] = list(clusters_doc.get("promoted_L1") or [])
    for clist in (clusters_doc.get("qualified_L2") or {}).values():
        all_clusters.extend(clist)

    if pattern_keys:
        wanted = set(pattern_keys)
        selected = [c for c in all_clusters if c["pattern_key"] in wanted]
    else:
        selected = sorted(all_clusters, key=lambda c: -c["support_count"])[:3]

    cases_out: list[dict[str, Any]] = []
    negatives_out: list[dict[str, Any]] = []
    distilled_rules: list[dict[str, Any]] = []

    scored_incidents = set()
    for idx, cobj in enumerate(selected, start=1):
        train_recs, sibling_recs = select_sibling_split(
            cobj, ev_index, train_size=train_size, test_size=test_size
        )
        if len(train_recs) < 2 or not sibling_recs:
            continue

        # 1. Distill generalized rule ONLY from early train subset (strictly blind to sibling_recs)
        tag = cobj["pattern_key"].split("_")[0].upper()[:4]
        sprompt = SIBLING_SYNTH_PROMPT.format(
            train_count=len(train_recs),
            pattern_key=cobj["pattern_key"],
            pattern_name=cobj["name"],
            tag=tag,
            records_block=synthesize.format_evidence_for_synthesis(train_recs),
        )
        senv = common.invoke_llm(sprompt, runner=runner, model=model, timeout_sec=240, max_turns=1)
        rule = common.extract_json_object(senv["result"]).get("rule") or {}
        rule.setdefault("id", f"GEN-{tag}-{idx:03d}")
        rule.setdefault("pattern_key", cobj["pattern_key"])
        distilled_rules.append({
            "pattern_key": cobj["pattern_key"],
            "train_ids": [r["id"] for r in train_recs],
            "unseen_sibling_ids": [r["id"] for r in sibling_recs],
            "rule": rule,
            "synth_cost_usd": senv["total_cost_usd"],
        })
        kb_text = _render_single_rule_context(rule)

        # 2. Evaluate on UNSEEN sibling commits (different functions/files!)
        for sib in sibling_recs:
            identity = next(m.get("incident_id") or m["commit"] for m in cobj["members"] if m["id"] == sib["id"])
            if identity in scored_incidents:
                continue
            sha = str(sib.get("full_commit") or (sib.get("commits") or [""])[0])
            if not sha:
                continue
            scored_incidents.add(identity)
            rel = str(sib["files"][0])
            try:
                excerpt_pre = run_ab.build_commit_excerpt(repo, sha, rel, pre_fix=True, stoplist=stoplist)
                excerpt_post = run_ab.build_commit_excerpt(repo, sha, rel, pre_fix=False, stoplist=stoplist)
            except Exception as exc:
                print(f"[skip] {sha[:10]}:{rel}: {exc}", file=sys.stderr, flush=True)
                continue

            jobs = [("A", "")] * k + [("B", kb_text)] * k + [("C", run_ab.PLACEBO_KNOWLEDGE)] * k
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
                futs = [
                    (arm, pool.submit(
                        run_ab.run_single_arm,
                        excerpt=excerpt_pre,
                        knowledge_text=ktxt,
                        stoplist=stoplist,
                        model=model,
                        runner=runner,
                    ))
                    for arm, ktxt in jobs
                ]
                arm_map: dict[str, list[dict[str, Any]]] = {"A": [], "B": [], "C": []}
                for arm, fut in futs:
                    arm_map[arm].append(fut.result())

            def _fmt(runs: list[dict[str, Any]]) -> str:
                valid = [r for r in runs if r.get("parse_ok", True)]
                return f"{sum(1 for r in valid if r['hit_gt'])}/{len(valid)}"

            print(
                f"[sibling:{cobj['pattern_key']}] {sha[:10]} ({rel.split('/')[-1]}): "
                f"A={_fmt(arm_map['A'])} B={_fmt(arm_map['B'])} C={_fmt(arm_map['C'])}",
                file=sys.stderr,
                flush=True,
            )
            cases_out.append({
                "id": sib["id"],
                "pattern_key": cobj["pattern_key"],
                "domain": sib.get("domain", ""),
                "commit": sha[:10],
                "commit_date": sib.get("commit_date", ""),
                "subject": sib.get("title", ""),
                "file": rel,
                "gt_functions": excerpt_pre["functions"],
                "rule_id": rule["id"],
                "valid_knowledge_ids": [rule["id"]],
                "arm_A_hits": _fmt(arm_map["A"]),
                "arm_B_hits": _fmt(arm_map["B"]),
                "arm_C_placebo_hits": _fmt(arm_map["C"]),
                "arm_A": arm_map["A"],
                "arm_B": arm_map["B"],
                "arm_C": arm_map["C"],
            })

            # Paired post-fix negative control
            r_a = run_ab.run_single_arm(excerpt=excerpt_post, knowledge_text="", stoplist=stoplist, model=model, runner=runner)
            r_b = run_ab.run_single_arm(excerpt=excerpt_post, knowledge_text=kb_text, stoplist=stoplist, model=model, runner=runner)
            negatives_out.append({
                "id": sib["id"],
                "pattern_key": cobj["pattern_key"],
                "commit": sha[:10],
                "file": rel,
                "paired_parse_ok": r_a["parse_ok"] and r_b["parse_ok"],
                "arm_A_finding_count": r_a["finding_count"],
                "arm_A_site_fp": r_a["hit_gt"],
                "arm_B_finding_count": r_b["finding_count"],
                "arm_B_site_fp": r_b["hit_gt"],
                "arm_B_cited_knowledge_ids": r_b["cited_knowledge_ids"],
            })

    queue = run_ab.score_causes(cases_out)
    totals = run_ab._summarize_totals(cases_out, negatives_out)
    gate = run_ab.evaluate_acceptance_gate(totals)
    return {
        "schema_version": 2,
        "experiment": "sibling_generalization_v5",
        "review_queue": queue,
        "provenance": {"acceptance_gate": "v5_paired_location_and_independent_cause_review"},
        "run_date_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "k": k,
        "train_size_per_cluster": train_size,
        "gate": gate,
        "totals": totals,
        "distilled_rules": distilled_rules,
        "holdout_cases": cases_out,
        "post_fix_negatives": negatives_out,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run v2 sibling-generalization A/B/C evaluation.")
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--pattern", action="append", default=[], help="Pattern key(s) to test")
    parser.add_argument("--k", type=int, default=2)
    parser.add_argument("--train-size", type=int, default=3)
    parser.add_argument("--test-size", type=int, default=2)
    parser.add_argument("--runner", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--max-workers", type=int, default=3)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    rep = run_sibling_generalization_eval(
        repo=args.repo,
        knowledge_dir=args.knowledge_dir,
        pattern_keys=args.pattern or None,
        k=args.k,
        train_size=args.train_size,
        test_size=args.test_size,
        runner=args.runner,
        model=args.model,
        max_workers=args.max_workers,
    )
    if args.out:
        common.atomic_write_json(args.out, rep)
    print(json.dumps({"gate": rep["gate"], "totals": rep["totals"], "out": str(args.out) if args.out else None}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
