#!/usr/bin/env python3
"""Big-Data Statistical Mining Engine for Historical DTS Cold-Start (0 LLM calls).

Designed to scale to 20,000+ historical DTS tickets without dumping raw records
into an LLM context window. Computes four objective statistical structures from
cleaned, learnable incidents:
1. File/directory co-change coupling graph (Support & directional Confidence).
2. File & function defect hotspot rankings (objectively selects L3 core files).
3. Orthogonal Feature x Feature failure co-occurrence matrix (self-test radar).
4. Per-pattern clusters with representative A-grade sampling for targeted synthesis.
"""

from __future__ import annotations

import argparse
import collections
import itertools
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clean  # noqa: E402
import cluster  # noqa: E402
import common  # noqa: E402
import extract  # noqa: E402

FEATURE_TAG_PATTERNS: dict[str, list[str]] = {
    "compat:B_format": [r"\bB_FORMAT\b", r"b_format", r"dolphin", r"B库", r"B 模式", r"mysql"],
    "compat:D_format": [r"\bD_FORMAT\b", r"d_format", r"shark", r"D兼容", r"D 模式", r"CONSTR_IDENTITY"],
    "storage:partition": [r"partition", r"分区", r"reindexPartIndex", r"SPLIT PARTITION", r"EXCHANGE PARTITION"],
    "storage:subpartition": [r"SubPartition", r"subpartition", r"二级分区"],
    "storage:segment_page": [r"SEGMENT_PAGE", r"CheckSegment", r"段页式", r"limited_ts", r"limited tablespace"],
    "storage:cstore_imcs": [r"CStore", r"cstore", r"IMCSTORED", r"UNIMCSTORED", r"imcstore", r"列存", r"HTAP"],
    "storage:ustore": [r"\bustore\b", r"\bubtree\b", r"UBTree"],
    "ha:dms_shared_storage": [r"ENABLE_DMS", r"\bDMS\b", r"ss_dms", r"资源池化", r"DRC"],
    "ha:reform_failover": [r"Reform", r"reform", r"Failover", r"failover", r"Switchover", r"switchover"],
    "ha:ondemand_rto": [r"ondemand", r"realtime_build", r"RealtimeBuild", r"按需回放", r"实时构建", r"极致RTO"],
    "ha:2pc_xact": [r"twophase", r"PreparedTransaction", r"2PC", r"两阶段"],
    "runtime:threadpool": [r"threadpool", r"ThreadPool", r"线程池", r"knl_session", r"knl_instance", r"knl_thread"],
    "runtime:guc_config": [r"\bguc\.cpp\b", r"set_config_option", r"BeginReportingGUCOptions", r"GUC"],
    "runtime:concurrent_ddl": [r"CONCURRENTLY", r"concurrently", r"deadlock", r"死锁", r"CleanupLock"],
    "runtime:relcache_gsc": [r"relcache", r"CacheInvalidateRelcache", r"NotifyGscDropDB", r"\bGSC\b", r"LocalCache"],
    "runtime:view_catalog": [r"pg_rewrite", r"ValidateDependView", r"FIRST", r"AFTER", r"attnum", r"heap_modify_tuple"],
    "runtime:stream_spq": [r"ThreadPoolStream", r"\bSPQ\b", r"\bsmp\b", r"userset", r"UserVar"],
}


def extract_feature_tags(record: dict[str, Any]) -> list[str]:
    hay = "\n".join([
        str(record.get("title") or ""),
        str(record.get("symptom") or ""),
        str(record.get("trigger_conditions") or ""),
        str(record.get("dev_rca") or ""),
        " ".join(record.get("files") or []),
        " ".join(record.get("functions") or []),
        " ".join(record.get("symbols") or []),
    ])
    tags: list[str] = []
    for tag, pats in FEATURE_TAG_PATTERNS.items():
        if any(re.search(p, hay, re.IGNORECASE) for p in pats):
            tags.append(tag)
    return sorted(tags)


def sample_representatives(
    records: list[dict[str, Any]],
    *,
    max_samples: int = 12,
) -> list[dict[str, Any]]:
    """Select diverse, high-signal representative incidents from a large cluster.

    Priority:
    1. A-grade `ticket_enriched` records over `commit_only`.
    2. Maximize distinct touched functions (avoid picking 10 commits on the same function).
    3. Spread chronologically (newest + earliest + middle).
    """
    if len(records) <= max_samples:
        return list(records)

    ranked = sorted(
        records,
        key=lambda r: (
            0 if r.get("source_quality") == "ticket_enriched" else 1,
            str(r.get("commit_date") or ""),
            str(r.get("id") or ""),
        ),
    )
    picked: list[dict[str, Any]] = []
    picked_ids: set[str] = set()
    seen_funcs: set[str] = set()

    # Pass 1: pick records introducing unseen functions
    for r in ranked:
        if len(picked) >= max_samples:
            break
        rfuncs = {fn.lower() for fn in (r.get("functions") or []) if fn}
        if not rfuncs or not (rfuncs <= seen_funcs):
            picked.append(r)
            picked_ids.add(str(r["id"]))
            seen_funcs |= rfuncs

    # Pass 2: fill remaining slots evenly across remaining records
    remaining = [r for r in ranked if str(r["id"]) not in picked_ids]
    if remaining and len(picked) < max_samples:
        need = max_samples - len(picked)
        step = max(1, len(remaining) // need)
        for r in remaining[::step]:
            if len(picked) >= max_samples:
                break
            picked.append(r)
            picked_ids.add(str(r["id"]))

    return picked


def mine_statistics(
    *,
    knowledge_dir: Path | None = None,
    config_dir: Path | None = None,
    min_cochange_support: int = 2,
    min_hotspot_count: int = 3,
    min_feature_pair_support: int = 3,
    max_samples_per_cluster: int = 12,
) -> dict[str, Any]:
    """Run full statistical mining over all cleaned, learnable evidence records (0 LLM calls)."""
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    ev_dir = kdir / "evidence"

    raw_total = 0
    rejected_total = 0
    learnable_by_commit: dict[str, dict[str, Any]] = {}
    learnable_by_domain: dict[str, list[dict[str, Any]]] = {}

    if ev_dir.is_dir():
        for ep in sorted(ev_dir.glob("*.jsonl")):
            rows = extract.load_evidence(ep)
            raw_total += len(rows)
            kept, rej = clean.filter_evidence_records(rows, config_dir=config_dir)
            rejected_total += len(rej)
            learnable_by_domain[ep.stem] = kept
            for r in kept:
                sha = (r.get("commits") or [str(r.get("id"))])[0][:10].lower()
                if sha not in learnable_by_commit or r.get("source_quality") == "ticket_enriched":
                    rec_copy = dict(r)
                    rec_copy.setdefault("domain", ep.stem)
                    learnable_by_commit[sha] = rec_copy

    unique_records = list(learnable_by_commit.values())
    grade_a = sum(1 for r in unique_records if r.get("source_quality") == "ticket_enriched")

    # 1. File co-change coupling graph (Support & directional Confidence)
    file_counts: collections.Counter[str] = collections.Counter()
    pair_counts: collections.Counter[tuple[str, str]] = collections.Counter()
    func_counts: collections.Counter[str] = collections.Counter()
    file_domains: dict[str, set[str]] = collections.defaultdict(set)

    for r in unique_records:
        dom = str(r.get("domain") or "")
        files = sorted({f.replace("\\", "/").lstrip("./") for f in (r.get("files") or []) if f})
        for f in files:
            file_counts[f] += 1
            if dom:
                file_domains[f].add(dom)
        for a, b in itertools.combinations(files, 2):
            pair_counts[(a, b)] += 1
        for fn in sorted({str(x).strip() for x in (r.get("functions") or []) if str(x).strip()}):
            func_counts[fn] += 1

    couplings: list[dict[str, Any]] = []
    for (fa, fb), sup in pair_counts.most_common():
        if sup < min_cochange_support:
            continue
        conf_a_to_b = round(sup / max(1, file_counts[fa]), 3)
        conf_b_to_a = round(sup / max(1, file_counts[fb]), 3)
        couplings.append({
            "file_a": fa,
            "file_b": fb,
            "support": sup,
            "conf_a_to_b": conf_a_to_b,
            "conf_b_to_a": conf_b_to_a,
            "domains": sorted(file_domains[fa] | file_domains[fb]),
        })

    # 2. File & function defect hotspot rankings (objectively nominates L3 core files)
    file_hotspots = [
        {
            "file": f,
            "dts_count": cnt,
            "domains": sorted(file_domains[f]),
            "l3_candidate": cnt >= min_hotspot_count,
        }
        for f, cnt in file_counts.most_common(25)
    ]
    func_hotspots = [
        {"function": fn, "dts_count": cnt}
        for fn, cnt in func_counts.most_common(25)
    ]

    # 3. Orthogonal Feature x Feature co-occurrence matrix
    feat_counts: collections.Counter[str] = collections.Counter()
    feat_pair_counts: collections.Counter[tuple[str, str]] = collections.Counter()
    feat_pair_domains: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    for r in unique_records:
        tags = extract_feature_tags(r)
        dom = str(r.get("domain") or "")
        for t in tags:
            feat_counts[t] += 1
        for ta, tb in itertools.combinations(tags, 2):
            # Prefer cross-dimension combinations (e.g. compat x storage, storage x ha)
            if ta.split(":")[0] == tb.split(":")[0]:
                continue
            feat_pair_counts[(ta, tb)] += 1
            if dom:
                feat_pair_domains[(ta, tb)].add(dom)

    feature_matrix = [
        {
            "feature_a": ta,
            "feature_b": tb,
            "support": sup,
            "domains": sorted(feat_pair_domains[(ta, tb)]),
        }
        for (ta, tb), sup in feat_pair_counts.most_common(30)
        if sup >= min_feature_pair_support
    ]

    # 4. Per-domain mining summary & representative cluster sampling
    clusters_doc, _ = cluster.build_clusters(knowledge_dir=kdir, config_dir=config_dir)
    ev_index = {str(r["id"]): r for rows in learnable_by_domain.values() for r in rows}

    def _enrich_cluster_samples(cobj: dict[str, Any]) -> dict[str, Any]:
        recs = [ev_index[eid] for eid in cobj.get("incident_ids", []) if eid in ev_index]
        reps = sample_representatives(recs, max_samples=max_samples_per_cluster)
        return {
            "pattern_key": cobj["pattern_key"],
            "name": cobj["name"],
            "domains": cobj["domains"],
            "support_count": cobj["support_count"],
            "representative_ids": [str(r["id"]) for r in reps],
            "representative_count": len(reps),
        }

    sampled_l1 = [_enrich_cluster_samples(c) for c in clusters_doc.get("promoted_L1") or []]
    sampled_l2 = {
        dom: [_enrich_cluster_samples(c) for c in clist]
        for dom, clist in (clusters_doc.get("qualified_L2") or {}).items()
    }

    per_domain_couplings: dict[str, list[dict[str, Any]]] = {}
    for dom in sorted(learnable_by_domain.keys()):
        per_domain_couplings[dom] = [c for c in couplings if dom in c["domains"]][:8]

    return {
        "schema_version": 2,
        "summary": {
            "raw_evidence_scanned": raw_total,
            "rejected_non_learnable": rejected_total,
            "unique_learnable_commits": len(unique_records),
            "grade_a_ticket_enriched": grade_a,
            "grade_b_commit_only": len(unique_records) - grade_a,
            "co_change_coupling_pairs": len(couplings),
            "l3_hotspot_candidates": sum(1 for h in file_hotspots if h["l3_candidate"]),
            "feature_matrix_combos": len(feature_matrix),
        },
        "co_change_couplings": couplings[:30],
        "per_domain_couplings": per_domain_couplings,
        "file_hotspots": file_hotspots,
        "function_hotspots": func_hotspots,
        "feature_matrix": feature_matrix,
        "sampled_clusters": {
            "promoted_L1": sampled_l1,
            "qualified_L2": sampled_l2,
        },
    }


def render_mining_report_md(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# 历史 DTS 大数据统计挖掘报告（0 LLM）",
        "",
        f"- 扫描原始记录：**{s['raw_evidence_scanned']}** 条（清洗剔除 **{s['rejected_non_learnable']}** 条笔误/低级编码/无信号噪声）",
        f"- 唯一有效可学 Commit：**{s['unique_learnable_commits']}** 条（A 级工单增强：{s['grade_a_ticket_enriched']}，B 级 commit_only：{s['grade_b_commit_only']}）",
        f"- 发现共变耦合文件对：**{s['co_change_coupling_pairs']}** 对 | 高危特性正交组合：**{s['feature_matrix_combos']}** 组 | L3 核心大文件候选：**{s['l3_hotspot_candidates']}** 个",
        "",
        "## 1. 高频共变耦合文件对（变更联动矩阵统计骨架）",
        "",
        "| 文件 A | 文件 B | 共变次数 | P(B\\|A) | P(A\\|B) | 涉及模块 |",
        "|---|---|---:|---:|---:|---|",
    ]
    for c in report["co_change_couplings"][:15]:
        lines.append(
            f"| `{c['file_a']}` | `{c['file_b']}` | {c['support']} | {c['conf_a_to_b']:.0%} | {c['conf_b_to_a']:.0%} | {', '.join(c['domains'])} |"
        )
    lines.extend([
        "",
        "## 2. 核心文件雷区热力榜（客观决定 L3 归属）",
        "",
        "| 源码文件 | 有效 DTS 数 | 所属模块 | 推荐单建 L3 |",
        "|---|---:|---|---|",
    ])
    for h in report["file_hotspots"][:12]:
        lines.append(
            f"| `{h['file']}` | {h['dts_count']} | {', '.join(h['domains'])} | {'是' if h['l3_candidate'] else '否'} |"
        )
    lines.extend([
        "",
        "## 3. 特性 × 特性正交爆雷矩阵（高危自测权威排名）",
        "",
        "| 特性维度 A | 特性维度 B | 历史爆雷次数 | 涉及模块 |",
        "|---|---|---:|---|",
    ])
    for fm in report["feature_matrix"][:15]:
        lines.append(
            f"| `{fm['feature_a']}` | `{fm['feature_b']}` | {fm['support']} | {', '.join(fm['domains'])} |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run 0-LLM big-data statistical mining on DTS evidence.")
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--config-dir", type=Path, default=None)
    parser.add_argument("--min-cochange", type=int, default=2)
    parser.add_argument("--min-hotspot", type=int, default=3)
    parser.add_argument("--min-feature-pair", type=int, default=3)
    parser.add_argument("--max-samples", type=int, default=12)
    args = parser.parse_args(argv)

    kdir = args.knowledge_dir or common.KNOWLEDGE_DIR
    rep = mine_statistics(
        knowledge_dir=kdir,
        config_dir=args.config_dir,
        min_cochange_support=args.min_cochange,
        min_hotspot_count=args.min_hotspot,
        min_feature_pair_support=args.min_feature_pair,
        max_samples_per_cluster=args.max_samples,
    )
    common.atomic_write_json(kdir / "mining_report.json", rep)
    common.atomic_write_text(kdir / "mining_report.md", render_mining_report_md(rep))
    print(json.dumps(rep["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
