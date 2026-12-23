"""Find recurring mechanisms using known labels and a bounded inverted index."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import re

from pathlib import Path

import clean
import common
import incidents
from signals import classify_incident, load_patterns_config  # public compatibility


STOP = set("""fix fixes fixed bugfix bug crash core coredump null true false return void error ereport
errmsg static bool int32 const else break case char sizeof auto struct issue assert failed problem
invalid sret rc_check securec_check securec_check_ss sizeof memset_s memcpy_s snprintf_s
u_sess g_instance t_thrd attr_storage attr_common attr_sql errcode_feature_not_supported
errcode_invalid_parameter_value pfree_ext oidisvalid objectidgetdatum values false true
attrattrid systable_endscan systable_beginscan searchsyscache1 stringinfodata appendstringinfo
initstringinfo int32 int64 uint32 uint64 pointergetdatum debug1 debug2 table index init
的问 解决 发生 出现 题时 放时 复线 时的 了对 时有 时出 时会 场景 信息 情况 修复 解决 问题 导致 错误 异常 出现 发生 场景 缺陷 失败 一个""".split())


def _terms(text):
    terms = set(re.findall(r"[a-z_][a-z0-9_]{3,}", text.lower()))
    terms.update(re.findall(r"(?=([\u4e00-\u9fff]{2}))", text))
    return {s for s in terms - STOP if len(s) <= 70}


def _anchors(r):
    """Limit the number of index entries per row, independently of corpus size."""
    delta = " ".join(clean._diff_delta_lines(r.get("diff_excerpt", "")))
    action = _terms(delta + " " + str(r.get("fix_shape") or ""))
    text = _terms(" ".join(str(r.get(k) or "") for k in
                           ("title", "ticket_title", "trigger_conditions", "symptom", "dev_rca")))
    functions = _terms(" ".join(r.get("functions") or []))
    return action, text, functions


def discover(rows, minimum):
    """No N*N distance matrix. Retrieve repeated two-signal keys and explicit RCA labels."""
    index = defaultdict(list)
    footprints = [_anchors(r) for r in rows]
    freq = Counter()
    for a, t, f in footprints:
        freq.update(a | t | f)

    def top(tokens, limit):
        return sorted((s for s in tokens if freq[s] >= minimum),
                      key=lambda s: (-len(s), freq[s], s))[:limit]

    for r, (a, t, f) in zip(rows, footprints):
        keys = set()
        for kind, value in (("mechanism", r.get("mechanism")), ("rca", r.get("dev_rca"))):
            norm = " ".join(str(value or "").lower().split())
            if len(norm) >= 3 and norm not in STOP:
                keys.add((kind, norm[:160]))
        # Never use a path alone as a root cause. Index the edit together with
        # the symptom, or two concrete changed identifiers for terse commits.
        for code in top(a | f, 5):
            for context in top(t, 4):
                if code != context:
                    keys.add(("edit+context", code, context))
        for x, y in combinations(sorted(top(a, 4)), 2):
            keys.add(("edit", x, y))
        if not (a or f) and (r.get("dev_rca") or r.get("symptom") or r.get("trigger_conditions")):
            for x, y in combinations(sorted(top(t, 4)), 2):
                keys.add(("text", x, y))
        for k in keys:
            index[k].append(r)

    # Multiple signatures can describe the exact same set of source rows.
    # Keep a single explanatory signature and avoid duplicate model calls.
    seen = set()
    order = {"mechanism": 0, "rca": 1, "edit+context": 2, "edit": 3, "text": 4}
    for key in sorted(index, key=lambda k: (order[k[0]], -sum(map(len, k[1:])), k)):
        members = index[key]
        if len(members) < minimum:
            continue
        family = tuple(sorted({r["incident_id"] for r in members}))
        if len(family) < minimum or family in seen:
            continue
        seen.add(family)
        yield "discovered_" + incidents.digest(key)[:16], " × ".join(key[1:]), members


def load_pool(kdir, config_dir=None):
    rows = incidents.annotate(incidents.records(kdir))
    kept, rejected = clean.filter_evidence_records(rows, config_dir=config_dir)
    return rows, kept, rejected


def build_clusters(*, knowledge_dir=None, config_dir=None, domains=None,
                   exclude_incident_ids=None, pool=None):
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    cfg = load_patterns_config(config_dir)
    minimum = max(2, int(cfg.get("min_support_l2", 2)))
    min_l3 = max(2, int(cfg.get("min_support_l3", 2)))
    cross = max(2, int(cfg.get("promote_to_l1_min_domains", 2)))
    rows, kept, rejected = pool if pool is not None else load_pool(kdir, config_dir)
    def eligible(r):
        return (not domains or r["domain"] in domains) and r["id"] not in (exclude_incident_ids or ())
    kept = [r for r in kept if eligible(r)]
    rejected = [r for r in rejected if eligible(r)]
    by_pattern, by_file = defaultdict(list), defaultdict(list)
    names = {}
    for r in kept:
        for key in r["matches"]:
            by_pattern[key].append(r)
        for path in set(r.get("files") or []):
            by_file[path].append(r)
    # Suppress a redundant lexical job when its exact evidence set already
    # has a known label. Subgroups of a broad label remain independent jobs.
    labeled = {frozenset(r["id"] for r in group) for group in by_pattern.values()}
    for key, name, members in discover(kept, minimum):
        if frozenset(r["id"] for r in members) in labeled:
            continue
        by_pattern[key] = members
        names[key] = name
    promoted, incubating, qualified, files = [], [], defaultdict(list), []
    covered = set()

    def describe(key, group):
        meta = cfg["patterns"].get(key, {})
        identities = sorted({r["incident_id"] for r in group})
        doms = sorted({r["domain"] for r in group})
        return dict(pattern_key=key, name=names.get(key, meta.get("name", key)),
                    description=meta.get("description", "重复信号，待核对根因与适用范围"),
                    origin="discovered" if key in names else "configured",
                    support_count=len(identities), incident_count=len(identities),
                    domains=doms, incident_ids=sorted(r["id"] for r in group),
                    independent_ids=identities,
                    commits=sorted({c for r in group for c in r.get("commits", [])}),
                    members=[{"id": r["id"], "domain": r["domain"], "incident_id": r["incident_id"],
                              "commit_date": r.get("commit_date", ""), "commit": (r.get("commits") or [""])[0],
                              "matched_signals": r["matches"].get(key, [])} for r in group])

    for key, group in sorted(by_pattern.items()):
        obj = describe(key, group)
        if obj["support_count"] < minimum:
            incubating.append(dict(obj, status="incubating"))
            continue
        subsets = defaultdict(list)
        for r in group:
            subsets[r["domain"]].append(r)
        # A cross-domain candidate never preempts a locally qualified family.
        # Promotion requires independent review of the same contract.
        # Repeated references to the same commits in multiple domain exports
        # are not evidence of independent cross-domain recurrence.
        membership = {d: {r["incident_id"] for r in rs} for d, rs in subsets.items()}
        distinct_scopes = any(a - b and b - a for a, b in combinations(membership.values(), 2))
        if len(subsets) >= cross and obj["support_count"] >= cross and distinct_scopes:
            promoted.append(dict(obj, status="candidate_L1"))
            covered.update(obj["incident_ids"])
        for dom, subset in sorted(subsets.items()):
            if len({r["incident_id"] for r in subset}) >= minimum:
                qualified[dom].append(dict(describe(key, subset), status="qualified_L2"))
                covered.update(r["id"] for r in subset)
    for path, group in sorted(by_file.items()):
        count = len({r["incident_id"] for r in group})
        if count >= min_l3:
            files.append({"file": path, "support_count": count,
                          "domains": sorted({r["domain"] for r in group}),
                          "pattern_keys": sorted({k for r in group for k in r["matches"]}),
                          "incident_ids": sorted({r["id"] for r in group})})
    unknown = sorted(r["id"] for r in kept if r["triage"] == "discovery")
    unmatched = sorted(r["id"] for r in kept if r["id"] not in covered)
    summary = dict(total_incidents_scanned=len(kept) + len(rejected),
                   independent_incidents=len({r["incident_id"] for r in kept}),
                   rejected_non_reusable=len(rejected), discovery_rows=len(unknown),
                   discovered_patterns=len(names), unmatched_rows=len(unmatched),
                   incubating_clusters=len(incubating), promoted_L1_clusters=len(promoted),
                   qualified_L2_clusters=sum(map(len, qualified.values())), qualified_L3_files=len(files))
    doc = dict(schema_version=5, summary=summary, promoted_L1=promoted, qualified_L2=dict(qualified),
               qualified_L3=files, rejected_incidents=rejected,
               thresholds=dict(min_support_l2=minimum, min_support_l3=min_l3, promote_to_l1_min_domains=cross))
    return doc, dict(schema_version=5, count=len(incubating), clusters=incubating,
                     discovery_ids=unknown, unmatched_ids=unmatched)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knowledge-dir", type=Path, default=common.KNOWLEDGE_DIR)
    parser.add_argument("--config-dir", type=Path)
    parser.add_argument("--domain", action="append")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    doc, pending = build_clusters(knowledge_dir=args.knowledge_dir, config_dir=args.config_dir, domains=args.domain)
    common.atomic_write_json(args.out or args.knowledge_dir / "clusters.json", doc)
    common.atomic_write_json(args.knowledge_dir / "incubator.json", pending)
    print(json.dumps(doc["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
