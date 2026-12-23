#!/usr/bin/env python3
"""Weekly Incremental Batch Learning & Anti-Rot Sync Orchestrator.

Runs the weekly operational loop cleanly without full re-learning:
1. Cleans incoming evidence (rejects typos, trivial coding mistakes, log-only commits).
2. Refreshes statistical mining (`mine.py`), cross-domain clustering (`cluster.py`),
   and coverage ledger (`coverage.py`).
3. Identifies:
   - `resynthesis_queue`: domains whose unsynthesized learnable evidence >= threshold (default 5).
   - `newly_promoted_l1`: cross-domain patterns that reached L1 promotion threshold but are not yet in global L1.
4. Optionally (`--execute`) triggers Claude / pluggable CLI runner to enrich ONLY queued domains
   and refresh promoted L1, then runs full-repo anti-rot verification (`verify --strict`).
5. Generates a 1-page human-readable weekly digest (`knowledge/weekly_digest_<YYYY-Www>.md`).
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clean  # noqa: E402
import cluster  # noqa: E402
import common  # noqa: E402
import coverage  # noqa: E402
import extract  # noqa: E402
import mine  # noqa: E402
import okf  # noqa: E402
import synthesize  # noqa: E402
import verify  # noqa: E402


def run_weekly_sync(
    *,
    repo: Path,
    knowledge_dir: Path | None = None,
    config_dir: Path | None = None,
    min_delta_to_resynth: int = 5,
    min_evidence: int = 2,
    execute: bool = False,
    apply_prune: bool = False,
    runner: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    kdir = knowledge_dir or common.KNOWLEDGE_DIR

    # 1. Refresh statistics, clusters, and coverage (0 LLM)
    mining_rep = mine.mine_statistics(knowledge_dir=kdir, config_dir=config_dir)
    common.atomic_write_json(kdir / "mining_report.json", mining_rep)
    common.atomic_write_text(kdir / "mining_report.md", mine.render_mining_report_md(mining_rep))

    clusters_doc, incubator_doc = cluster.build_clusters(knowledge_dir=kdir, config_dir=config_dir)
    common.atomic_write_json(kdir / "clusters.json", clusters_doc)
    common.atomic_write_json(kdir / "incubator.json", incubator_doc)

    # 2. Compute weekly resynthesis queue (based on LEARNABLE unsynthesized delta only!)
    resynthesis_queue: list[dict[str, Any]] = []
    ev_dir = kdir / "evidence"
    if ev_dir.is_dir():
        for ep in sorted(ev_dir.glob("*.jsonl")):
            dom = ep.stem
            rows = extract.load_evidence(ep)
            learnable, rejected = clean.filter_evidence_records(rows, config_dir=config_dir)
            learnable_ids = {str(r["id"]) for r in learnable}
            dp = okf.resolve_pack_path(kdir / "domains" / dom)
            synth_ids: set[str] = set()
            if dp is not None:
                synth_ids = set(okf.load_knowledge_pack(dp).get("evidence_ids") or [])
            delta_ids = sorted(learnable_ids - synth_ids)
            if len(delta_ids) >= min_delta_to_resynth:
                resynthesis_queue.append({
                    "domain": dom,
                    "new_learnable_count": len(delta_ids),
                    "rejected_noise_count": len(rejected),
                    "sample_new_ids": delta_ids[:10],
                })

    # 3. Detect newly promoted cross-domain L1 patterns not yet present in L1 global
    existing_l1_keys: set[str] = set()
    gp = okf.resolve_pack_path(kdir / "global")
    if gp is not None:
        gdoc = okf.load_knowledge_pack(gp)
        existing_l1_keys = {str(it.get("pattern_key") or "") for it in gdoc.get("items") or [] if it.get("pattern_key")}

    newly_promoted_l1 = [
        {
            "pattern_key": c["pattern_key"],
            "name": c["name"],
            "domains": c["domains"],
            "support_count": c["support_count"],
        }
        for c in (clusters_doc.get("promoted_L1") or [])
        if c["pattern_key"] not in existing_l1_keys
    ]

    # 4. Optional execution: enrich queued domains & promoted L1 via Claude / pluggable runner
    executed: list[dict[str, Any]] = []
    if execute:
        for q in resynthesis_queue:
            rep = synthesize.synthesize_domain(
                domain=q["domain"],
                repo=repo,
                knowledge_dir=kdir,
                model=model,
                runner=runner,
                max_records=0,
                batch_size=20,
                filter_learnable=True,
                min_evidence=min_evidence,
            )
            executed.append({"action": "enrich_domain", "domain": q["domain"], "result": rep})
        if newly_promoted_l1:
            l1_rep = synthesize.synthesize_promoted_l1(
                repo=repo,
                knowledge_dir=kdir,
                config_dir=config_dir,
                model=model,
                runner=runner,
            )
            executed.append({"action": "refresh_promoted_l1", "result": l1_rep})

    # 5. Full-repo hygiene & anti-rot verification
    clean_rep = clean.clean_knowledge_base(
        repo=repo,
        knowledge_dir=kdir,
        config_dir=config_dir,
        min_evidence=min_evidence,
        apply=apply_prune,
    )
    verify_rep = verify.verify_knowledge(
        repo=repo,
        knowledge_dir=kdir,
        config_dir=config_dir,
        require_witness=True,
        min_evidence=min_evidence,
    )
    cov_rep = coverage.build_coverage(knowledge_dir=kdir, config_dir=config_dir)
    common.atomic_write_json(kdir / "coverage.json", cov_rep)

    iso_year, iso_week, _ = datetime.date.today().isocalendar()
    week_tag = f"{iso_year}-W{iso_week:02d}"
    digest_path = kdir / f"weekly_digest_{week_tag}.md"

    result = {
        "schema_version": 2,
        "week": week_tag,
        "min_delta_to_resynth": min_delta_to_resynth,
        "mining_summary": mining_rep["summary"],
        "resynthesis_queue": resynthesis_queue,
        "newly_promoted_l1": newly_promoted_l1,
        "executed": executed,
        "kb_pruning": clean_rep["kb_pruning"],
        "verify": {
            "status": verify_rep["status"],
            "counts": verify_rep["counts"],
            "failure_count": verify_rep["failure_count"],
            "advisory_count": verify_rep["advisory_count"],
            "failures": verify_rep["failures"],
        },
        "digest_path": str(digest_path),
    }

    digest_lines = [
        f"# DTS 知识库每周增量同步周报（{week_tag}）",
        "",
        "## 1. 全量原料与清洗水位",
        f"- 原始证据总量：**{mining_rep['summary']['raw_evidence_scanned']}** 条（清洗拦截 **{mining_rep['summary']['rejected_non_learnable']}** 条笔误/低级编码/无信号噪声）",
        f"- 唯一有效可学 Commit：**{mining_rep['summary']['unique_learnable_commits']}** 条（A 级工单：{mining_rep['summary']['grade_a_ticket_enriched']}，B 级 commit_only：{mining_rep['summary']['grade_b_commit_only']}）",
        f"- 孵化池（单单待复现模式）：**{incubator_doc['count']}** 个",
        "",
        "## 2. 本周触发队列",
        f"- **待补厚模块队列**（未蒸馏有效增量 >= {min_delta_to_resynth} 单）：**{len(resynthesis_queue)}** 个",
    ]
    for q in resynthesis_queue:
        digest_lines.append(f"  - `{q['domain']}`：新增 **{q['new_learnable_count']}** 条可学 DTS（已清洗掉 {q['rejected_noise_count']} 条噪声）")
    digest_lines.append(f"- **新晋升 L1 跨模块模式**：**{len(newly_promoted_l1)}** 个")
    for p in newly_promoted_l1:
        digest_lines.append(f"  - `{p['pattern_key']}`（{p['name']}，跨 `{', '.join(p['domains'])}`，共 {p['support_count']} 单）")
    digest_lines.extend([
        "",
        "## 3. 全仓防腐体检与自动清理",
        f"- 严格校验状态：**{verify_rep['status']}**（L1={verify_rep['counts']['L1_global']}，L2={verify_rep['counts']['L2_domain']}，L3={verify_rep['counts']['L3_file']}，failures={verify_rep['failure_count']}，advisories={verify_rep['advisory_count']}）",
        f"- 本周检出待清理/已清理过拟合或过期条目：**{clean_rep['kb_pruning']['pruned_count']}** 条",
        "",
    ])
    common.atomic_write_text(digest_path, "\n".join(digest_lines))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run weekly incremental DTS knowledge sync and anti-rot check.")
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--config-dir", type=Path, default=None)
    parser.add_argument("--min-delta", type=int, default=5, help="Unsynthesized learnable DTS threshold to trigger domain enrichment")
    parser.add_argument("--min-evidence", type=int, default=2)
    parser.add_argument("--execute", action="store_true", default=False, help="Invoke LLM runner to enrich queued domains & promoted L1")
    parser.add_argument("--apply-prune", action="store_true", default=False, help="Auto-prune stale/overfit entries during weekly sync")
    parser.add_argument("--runner", default=None)
    parser.add_argument("--model", default=None)
    args = parser.parse_args(argv)

    rep = run_weekly_sync(
        repo=args.repo,
        knowledge_dir=args.knowledge_dir,
        config_dir=args.config_dir,
        min_delta_to_resynth=args.min_delta,
        min_evidence=args.min_evidence,
        execute=args.execute,
        apply_prune=args.apply_prune,
        runner=args.runner,
        model=args.model,
    )
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["verify"]["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
