#!/usr/bin/env python3
"""Build an incident baseline, then update only changed, corroborated patterns."""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

import cluster
import common
import coverage
import ingest
import learning
import mine
import verify


def run(*, repo, knowledge_dir=None, config_dir=None, mode="historical", tickets=None,
        cutoff_date=None, link_git=False, min_delta=5, min_evidence=2, max_samples=12,
        execute=False, runner=None, reviewer=None, model=None, work_dir=None,
        limit=0, pattern=None, domain=None):
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    if mode not in ("historical", "incremental") or min_delta < 1:
        raise ValueError("Invalid learning mode or delta threshold")
    if min_evidence < 2 or max_samples < min_evidence or min_evidence > 6 or limit < 0:
        raise ValueError("Require 2-6 independent sources and at least that many samples")
    imported = None
    if tickets:
        imported = ingest.import_tickets(tickets, kdir, cutoff=cutoff_date,
                                         repo=repo if link_git else None, config_dir=config_dir)
    pool = cluster.load_pool(kdir, config_dir)
    doc, pending = cluster.build_clusters(knowledge_dir=kdir, config_dir=config_dir, pool=pool)
    report = mine.mine_statistics(knowledge_dir=kdir, config_dir=config_dir, pool=pool,
                                  clusters_doc=doc, max_samples_per_cluster=max_samples)
    for name, data in [("clusters", doc), ("incubator", pending), ("mining_report", report)]:
        common.atomic_write_json(kdir / (name + ".json"), data)
    common.atomic_write_text(kdir / "mining_report.md", mine.render_mining_report_md(report))
    ctx = learning.plan(kdir, pool, doc, report, mode=mode, min_delta=min_delta, max_samples=max_samples,
                        min_evidence=min_evidence)
    plan = [{k: t[k] for k in ("id", "name", "domain", "support", "delta", "representative_ids", "signature")}
            for t in ctx["tasks"]]
    plan_path = kdir / ("learning_plan.json" if mode == "historical" else "incremental_plan.json")
    common.atomic_write_json(plan_path, {"mode": mode, "tasks": plan})
    outcome = learning.run_tasks(ctx, kdir=kdir, repo=repo, config_dir=config_dir, execute=execute,
                                 runner=runner, reviewer=reviewer, model=model, work_dir=work_dir,
                                 min_evidence=min_evidence, limit=limit, pattern=pattern, domain=domain)
    if outcome["failures"] or execute or work_dir:
        common.atomic_write_json(kdir / "learning_failures.json", outcome["failures"])
    if outcome["completed"]:
        done = set(outcome["completed"])
        common.atomic_write_json(plan_path,
                                 {"mode": mode, "tasks": [p for p in plan if p["id"] not in done]})
    cov = coverage.build_coverage(knowledge_dir=kdir, config_dir=config_dir, min_delta=min_delta, pool=pool)
    common.atomic_write_json(kdir / "coverage.json", cov)
    checks = verify.verify_knowledge(repo=repo, knowledge_dir=kdir, config_dir=config_dir,
                                     min_evidence=min_evidence, require_witness=True)
    if checks["advisories"]:
        checks["status"] = "FAIL"
    cross = [p for p in plan if p["domain"] == learning.GLOBAL]
    result = dict(mode=mode, imported=imported, mining_summary=report["summary"],
                  resynthesis_queue=ctx["queue"], cross_domain_candidates=cross,
                  planned_patterns=len(plan), pending_patterns=len(ctx["outstanding"]) - len(outcome["completed"]),
                  **outcome, verify=checks)
    if mode == "incremental":
        year, week, _ = datetime.date.today().isocalendar()
        tag = f"{year}-W{week:02d}"
        path = kdir / f"weekly_digest_{tag}.md"
        result["digest_path"] = str(path)
        lines = [f"# DTS 知识库每周增量同步周报（{tag}）", "",
                 f"当前有 {report['summary']['independent_incidents']} 个独立事故，"
                 f"{len(pending['unmatched_ids'])} 条记录暂缺其他事故印证。",
                 f"本次计划复核 {len(plan)} 个模式，其中 {len(cross)} 个涉及跨模块候选。",
                 f"存量和增量合计还有 {result['pending_patterns']} 个模式未完成复核。",
                 f"已完成 {len(outcome['completed'])} 个模式，发布或修订 {len(outcome['published'])} 条知识。",
                 f"有 {len(outcome['failures'])} 个任务未通过，仍在待处理清单中。",
                 f"严格校验结果为 {checks['status']}。", "", "## 本次涉及的候选模式", ""]
        lines += [f"- {p['domain']} · {p['name']}（{p['support']} 个独立事故）" for p in plan[:50]]
        if len(plan) > 50:
            lines.append("完整清单见 incremental_plan.json。")
        if not plan:
            lines.append("本周没有需要复核的增量模式。")
        common.atomic_write_text(path, "\n".join(lines) + "\n")
    return result


def main(argv=None, *, default_mode="historical"):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("historical", "incremental"), default=default_mode)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--knowledge-dir", type=Path, default=common.KNOWLEDGE_DIR)
    parser.add_argument("--config-dir", type=Path)
    parser.add_argument("--tickets", type=Path, help="DTS JSON or JSONL export. Upserted before planning.")
    parser.add_argument("--link-git", action="store_true", help="Resolve mr_commits and read local diffs")
    parser.add_argument("--cutoff-date", help="Reserve entire linked incidents on/after YYYY-MM-DD")
    parser.add_argument("--min-delta", type=int, default=5)
    parser.add_argument("--min-evidence", type=int, default=2)
    parser.add_argument("--max-samples", type=int, default=12)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--pattern", help="Restrict to one pattern key")
    parser.add_argument("--domain", help="Restrict to one domain or __global__")
    parser.add_argument("--work-dir", type=Path, help="Export prompts and read fingerprinted *.answer.json")
    parser.add_argument("--execute", action="store_true", help="Use CLI for missing answers, including reviews")
    parser.add_argument("--runner")
    parser.add_argument("--reviewer", help="Independent reviewer CLI. Defaults to fresh runner invocation")
    parser.add_argument("--model")
    args = parser.parse_args(argv)
    if args.execute and not args.work_dir:
        args.work_dir = args.knowledge_dir / ".learning_work"
    rep = run(**vars(args))
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in rep.items()}, ensure_ascii=False, indent=2))
    return 0 if rep["verify"]["status"] == "PASS" and not rep["failures"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
