"""Incident-level statistics. Co-occurrence suggests investigation, never causation."""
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
import cluster  # noqa: E402
import common  # noqa: E402
import incidents  # noqa: E402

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



_TAGS = {t: re.compile("|".join(ps), re.I) for t, ps in FEATURE_TAG_PATTERNS.items()}


def feature_sources(record):
    """Separate explicit scenario descriptions, code markers and path-only hints."""
    sources = {
        "scenario": " ".join(str(record.get(k) or "") for k in
                             ("title", "ticket_title", "symptom", "trigger_conditions", "repro", "dev_rca", "mechanism")),
        "code": " ".join((record.get("functions") or []) + (record.get("symbols") or [])),
        "path": " ".join(record.get("files") or []),
    }
    return {src: {tag for tag, regex in _TAGS.items() if regex.search(text)}
            for src, text in sources.items()}


def extract_feature_tags(record):
    return sorted(feature_sources(record)["scenario"])


def sample_representatives(records, *, max_samples=12, priority=()):
    """Sample independent cases, covering new evidence, dates and different contexts."""
    if max_samples < 1:
        return []
    priority = set(priority)
    if any("incident_id" not in r for r in records):
        records = incidents.annotate(records)
    def quality(r):
        return (r["incident_id"] in priority, bool(r.get("dev_rca")),
                r.get("source_quality") == "ticket_enriched", bool(r.get("diff_excerpt")),
                r.get("commit_date") or "", r["id"])
    ranked = sorted(records, key=quality, reverse=True)
    picked, ids, covered = [], set(), set()
    def facets(r):
        return {("domain", r.get("domain")), ("version", r.get("version")),
                ("year", (r.get("commit_date") or "")[:4]), ("severity", r.get("severity")),
                ("test_gap", r.get("test_gap")), ("mechanism", r.get("mechanism")),
                *(("function", f) for f in (r.get("functions") or []))}
    def take(r):
        if len(picked) < max_samples and r["incident_id"] not in ids:
            picked.append(r)
            ids.add(r["incident_id"])
            covered.update(facets(r))
    if ranked:
        take(ranked[0])
        # Reserve a slot for a different domain on cross-domain candidates.
        for r in ranked:
            if r.get("domain") != ranked[0].get("domain") and r["incident_id"] not in ids:
                take(r)
                break
        for r in ranked:
            if r["incident_id"] in priority and len(picked) < max(1, max_samples // 2):
                take(r)
        dated = [r for r in ranked if r.get("commit_date")]
        if dated:
            take(max(dated, key=lambda r: r["commit_date"]))
            take(min(dated, key=lambda r: r["commit_date"]))
    for r in ranked:
        if len(picked) == max_samples:
            break
        if facets(r) - covered:
            take(r)
    for r in ranked:
        if len(picked) == max_samples:
            break
        take(r)
    return picked


def ticket_profile(groups):
    """Count explicit facts once per incident per value. No inferred RCA or outcome."""
    fields = ("version", "severity", "trigger_conditions", "repro", "dev_rca", "mechanism",
              "fix_shape", "test_gap", "expected_result", "actual_result")
    populated = dict.fromkeys(fields, 0)
    frequencies = {key: collections.Counter() for key in fields}
    for rows in groups.values():
        for key in fields:
            values = {" ".join(str(r[key]).split()) for r in rows if r.get(key)}
            values.discard("")
            if values:
                populated[key] += 1
                frequencies[key].update(sorted(values))
    repeated = {k: [{"value": val[:180], "incidents": count}
                    for val, count in sorted(c.items(), key=lambda p: (-p[1], p[0]))[:10] if count >= 2]
                for k, c in frequencies.items()}
    return {"with_field": populated, "repeated_values": repeated}


def _scope(rows, support, feature_min, hotspot_min, scope):
    """Use the same population for both numerators and denominators."""
    groups = incidents.group(rows)
    files, functions, pairs, features, combos = (collections.Counter() for _ in range(5))
    domains, pair_domains, combo_domains = (collections.defaultdict(set) for _ in range(3))
    code_tags, path_tags = collections.Counter(), collections.Counter()
    oversized = 0
    for cases in groups.values():
        touched, cochanged, funcs, tags, together, code, paths = (set() for _ in range(7))
        for r in cases:
            dom = r["domain"]
            fs = {p.replace("\\", "/").lstrip("./") for p in r.get("files", []) if p}
            touched.update(fs)
            for f in fs:
                domains[f].add(dom)
            if len(fs) <= 64:
                for pair in itertools.combinations(sorted(fs), 2):
                    cochanged.add(pair)
                    pair_domains[pair].add(dom)
            else:
                oversized += 1
            funcs.update(r.get("functions") or [])
            src = r["_features"]
            tags.update(src["scenario"])
            code.update(src["code"])
            paths.update(src["path"])
            for pair in itertools.combinations(sorted(src["scenario"]), 2):
                if pair[0].split(":")[0] != pair[1].split(":")[0]:
                    together.add(pair)
                    combo_domains[pair].add(dom)
        files.update(sorted(touched))
        functions.update(sorted(funcs))
        pairs.update(sorted(cochanged))
        features.update(sorted(tags))
        combos.update(sorted(together))
        code_tags.update(sorted(code - tags))
        path_tags.update(sorted(paths - code - tags))

    def ranked(counter):
        return sorted(counter.items(), key=lambda item: (-item[1], item[0]))

    couplings = [{"file_a": a, "file_b": b, "support": n,
                  "a_count": files[a], "b_count": files[b],
                  "conf_a_to_b": round(n / files[a], 3), "conf_b_to_a": round(n / files[b], 3),
                  "lift": round(n * len(groups) / (files[a] * files[b]), 3),
                  "domains": sorted(pair_domains[(a, b)])}
                 for (a, b), n in ranked(pairs) if n >= support]
    matrix = [{"feature_a": a, "feature_b": b, "support": n,
               "domains": sorted(combo_domains[(a, b)]),
               "lift": round(n * len(groups) / (features[a] * features[b]), 3)}
              for (a, b), n in ranked(combos) if n >= feature_min]
    return {"scope": scope, "independent_incidents": len(groups), "oversized_rows_excluded_from_pairs": oversized,
            "ticket_profile": ticket_profile(groups),
            "co_change_couplings": couplings, "feature_matrix": matrix,
            "code_only_signals": dict(code_tags), "path_only_signals": dict(path_tags),
            "file_hotspots": [{"file": f, "dts_count": n, "domains": sorted(domains[f]),
                               "l3_candidate": n >= hotspot_min} for f, n in ranked(files)[:25]],
            "function_hotspots": [{"function": f, "dts_count": n} for f, n in ranked(functions)[:25]]}


def mine_statistics(*, knowledge_dir=None, config_dir=None, min_cochange_support=2, min_hotspot_count=3,
                    min_feature_pair_support=3, max_samples_per_cluster=12, pool=None, clusters_doc=None):
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    pool = pool if pool is not None else cluster.load_pool(kdir, config_dir)
    raw, kept, rejected = pool
    if clusters_doc is None:
        clusters_doc, _ = cluster.build_clusters(knowledge_dir=kdir, config_dir=config_dir, pool=pool)
    by_domain = collections.defaultdict(list)
    index = {}
    for r in kept:
        index[r["id"]] = r
        by_domain[r["domain"]].append(dict(r, _features=feature_sources(r)))

    def stats(rows, name):
        return _scope(rows, min_cochange_support, min_feature_pair_support, min_hotspot_count, name)
    local = {d: stats(rows, d) for d, rows in by_domain.items()}
    overall = stats([r for group in by_domain.values() for r in group], "all")
    enriched = {r["incident_id"] for r in kept if r.get("source_quality") == "ticket_enriched"}

    def sample(g):
        reps = sample_representatives([index[e] for e in g["incident_ids"]], max_samples=max_samples_per_cluster)
        return {**{k: g[k] for k in ("pattern_key", "name", "origin", "domains", "support_count")},
                "representative_ids": [r["id"] for r in reps], "representative_count": len(reps)}
    candidates = {"promoted_L1": [sample(g) for g in clusters_doc["promoted_L1"]],
                  "qualified_L2": {d: [sample(g) for g in groups] for d, groups in clusters_doc["qualified_L2"].items()}}
    return {"schema_version": 5,
            "summary": {"raw_evidence_scanned": len(raw), "rejected_non_learnable": len(rejected),
                        "unique_learnable_commits": len({c for r in kept for c in r.get("commits", [])}),
                        "independent_incidents": overall["independent_incidents"],
                        "grade_a_ticket_enriched": len(enriched),
                        "grade_b_commit_only": overall["independent_incidents"] - len(enriched),
                        "co_change_coupling_pairs": len(overall["co_change_couplings"]),
                        "l3_hotspot_candidates": sum(h["l3_candidate"] for h in overall["file_hotspots"]),
                        "feature_matrix_combos": len(overall["feature_matrix"]),
                        **{k: clusters_doc["summary"][k] for k in ("discovery_rows", "discovered_patterns", "unmatched_rows")}},
            **overall, "per_domain": local,
            "per_domain_couplings": {d: v["co_change_couplings"][:8] for d, v in local.items()},
            "sampled_clusters": candidates}


def render_mining_report_md(report):
    s = report["summary"]
    lines = ["# 历史 DTS 事故分析", "",
             f"扫描 {s['raw_evidence_scanned']} 条记录，过滤 {s['rejected_non_learnable']} 条明确噪声，"
             f"合并后有 **{s['independent_incidents']} 个独立事故**。其中 {s['grade_a_ticket_enriched']} 个有工单信息，"
             f"{s['grade_b_commit_only']} 个仅有提交记录。",
             f"未命中预设标签的记录有 {s['discovery_rows']} 条。共发现 {s['discovered_patterns']} 个重复信号组合，"
             f"仍有 {s['unmatched_rows']} 条记录未获得其他事故印证。", "",
             "共变频率基于入库事故，不能推算产品故障率。特性组合只统计场景文本共现。"
             "文件路径与代码标识符仅供检索。候选模式需要核对独立事故、反例和源码。", "",
             "## 工单信息覆盖", ""]
    profile = report["ticket_profile"]
    fields = profile["with_field"]
    lines += [f"有明确根因的事故 {fields['dev_rca']} 个，提供触发条件的 {fields['trigger_conditions']} 个，"
              f"有复现步骤的 {fields['repro']} 个，记录修复方式的 {fields['fix_shape']} 个，"
              f"说明测试缺口的 {fields['test_gap']} 个。"]
    for key, name in (("mechanism", "机制"), ("dev_rca", "根因"), ("fix_shape", "修复方式"), ("test_gap", "测试缺口")):
        top = profile["repeated_values"][key]
        if top:
            lines += ["", f"### 重复出现的{name}（按原文归并）", ""]
            lines.extend(f"- {r['incidents']} 个事故 · {r['value']}" for r in top)
    lines += ["", "## 文件共变", "", "| 文件 A | 文件 B | 独立事故 | 同改 B 占改 A 的比例 | 提升度 |",
             "|---|---|---:|---:|---:|"]
    for c in report["co_change_couplings"][:15]:
        lines.append(f"| {c['file_a']} | {c['file_b']} | {c['support']} | {c['conf_a_to_b']:.0%} | {c['lift']} |")
    lines += ["", "## 场景文本中的特性组合", "", "| 特性 A | 特性 B | 独立事故 | 提升度 |", "|---|---|---:|---:|"]
    for c in report["feature_matrix"][:15]:
        lines.append(f"| {c['feature_a']} | {c['feature_b']} | {c['support']} | {c['lift']} |")
    if not report["feature_matrix"]:
        lines.append("| 未达到支持度门槛 | | | |")
    for dom, groups in report["sampled_clusters"]["qualified_L2"].items():
        lines += ["", "## " + dom, "", "| 候选模式 | 来源 | 独立事故 | 代表证据（最多三条） |", "|---|---|---:|---|"]
        for g in sorted(groups, key=lambda x: -x["support_count"]):
            name = g["name"].replace("|", "/").replace("\n", " ")
            lines.append(f"| {name} | {g['origin']} | {g['support_count']} | " +
                         ", ".join(g["representative_ids"][:3]) + " |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knowledge-dir", type=Path, default=common.KNOWLEDGE_DIR)
    parser.add_argument("--config-dir", type=Path)
    parser.add_argument("--min-cochange", type=int, default=2)
    parser.add_argument("--min-hotspot", type=int, default=3)
    parser.add_argument("--min-feature-pair", type=int, default=3)
    parser.add_argument("--max-samples", type=int, default=12)
    args = parser.parse_args(argv)
    rep = mine_statistics(knowledge_dir=args.knowledge_dir, config_dir=args.config_dir,
                          min_cochange_support=args.min_cochange, min_hotspot_count=args.min_hotspot,
                          min_feature_pair_support=args.min_feature_pair, max_samples_per_cluster=args.max_samples)
    common.atomic_write_json(args.knowledge_dir / "mining_report.json", rep)
    common.atomic_write_text(args.knowledge_dir / "mining_report.md", render_mining_report_md(rep))
    print(json.dumps(rep["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
