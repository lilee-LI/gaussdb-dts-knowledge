#!/usr/bin/env python3
"""Anti-randomness paired A/B/C evaluator powered by local Claude CLI (v2).

Fixes from review:
- Full multi-hunk ground truth (all hunk ranges + function names; never hardcoded to hunks[0]).
- Function-name-first matching + stoplist filtering on changed tokens (drops return/true/bool/NULL).
- Unconditional paired A/B/C across ALL holdout cases (eliminates selection bias).
- Dose/structure-matched Placebo Arm C (2 L1 + 6 L2 + 3 exclusions from unrelated domains).
- Full frozen provenance (UTC date, claude CLI version, observed models, prompt & KB sha256).
- Explicit `parse_ok` / `error` tracking with 1 retry (failures excluded from valid denominator).
- Post-fix negative controls evaluate BOTH Arm A and Arm B, reporting total `finding_count`.
- Offline `--rescore <eval.json>` mode to recompute metrics with updated scoring rules.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "runtime"))
import common  # noqa: E402
import okf  # noqa: E402
import router  # noqa: E402

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\s*(.*)$")
FUNC_NAME_RE = re.compile(r"([A-Za-z_~][A-Za-z0-9_:]*)\s*\(")

REVIEW_PROMPT = """You are a senior GaussDB/openGauss C++ kernel code reviewer.
Review ONLY the source code excerpt below from `{rel_path}` and report ONLY real, concrete kernel bugs (correctness, memory safety, concurrency, privilege/security, or broken invariants).
Do NOT speculate or report style issues. Return an empty `findings` list if the code looks sound.
If your finding relies on any item in the Repo-Specific Knowledge section below, you MUST include its exact ID (e.g. `GLB-001`, `DOM-...`, `FIL-...`) in `cited_knowledge_ids`; otherwise leave `cited_knowledge_ids` empty.
{knowledge_section}
=== TARGET SOURCE EXCERPT (`{rel_path}`, lines {start_line}-{end_line}) ===
```cpp
{code_excerpt}
```

Return ONLY a single valid JSON object:
{{
  "findings": [
    {{
      "line_range": "start-end",
      "function": "function_name",
      "cited_knowledge_ids": ["GLB-...", "DOM-...", "FIL-..."],
      "root_cause": "concise description of the concrete bug",
      "confidence": "high|medium"
    }}
  ]
}}
"""

# Dose- and structure-matched Placebo Arm C (2 L1 + 6 L2 + 3 exclusions from unrelated domains)
PLACEBO_KNOWLEDGE = """## GaussDB Repo-Specific Knowledge (domain=placebo_unrelated, mode=dev)
Only apply items verified against the actual code below; respect negative controls to avoid false positives.

### L1 Global Knowledge (Repo-Wide)
- [PLC-GLB-001] Threadpool GUC instance memory guard: In threadpool mode, InitializeOneGUCOption must not overwrite variables inside g_instance (knl_instance_context) for PGC_SIGHUP parameters during per-session initialization.
  Check: Verify conf->variable range check before writing *conf->variable.
  Valid/Exception: Postmaster startup (!IsUnderPostmaster) writing g_instance is expected.
- [PLC-GLB-002] Internal UDF superuser self-check: SQL-callable internal admin functions registered in builtin_funcs.ini must self-check superuser() inside destructive branches rather than relying only on proacl scripts.
  Check: Check destructive branches in internal admin UDFs for explicit superuser() guard.
  Valid/Exception: Read-only diagnostic branches do not require superuser().

### L2 Domain Knowledge
- [PLC-DOM-001] Replication pq_getmessage maxlen=0 disables cap: Passing maxlen=0 to pq_getmessage in walsender/datasender relies only on MaxAllocSize (~1GB); pass MAX_REPLICATION_PROTOCOL_MSG_LEN on all 4 replication handshake/message read points.
  Check: Verify pq_getmessage calls in walsender.cpp and datasender.cpp pass bounded maxlen.
  Valid/Exception: Client-side COPY/Query reads intentionally use maxlen=0.
- [PLC-DOM-002] OpFusion unnamed portal hash removal: OpFusion::storeFusion must call removeFusionFromHtab(m_local.m_portalName) before pfree_ext in the unnamed portal branch to avoid dangling pointers in pn_fusion_htab.
  Check: Verify removeFusionFromHtab precedes pfree_ext in storeFusion.
  Valid/Exception: When m_local.m_portalName is already NULL, removeFusionFromHtab is a no-op.
- [PLC-DOM-003] Numeric repeat decompression width: NumericDecompressRepeatOneValue repeats must use int32 rather than uint16, and Int32ValueLog must handle values > PG_UINT16_MAX.
  Check: Check repeats parameter width and Int32ValueLog bit shifts in cstore_compress.cpp.
  Valid/Exception: Columns guaranteed to have <= 65535 rows per CU are unaffected.
- [PLC-DOM-004] Realtime build failover sync record handoff: TrxnManagerAddTrxnRecord must hand off sync records to trxnLine.redoThd before DereferenceRedoItem during SS_ONDEMAND_REALTIME_BUILD_FAILOVER.
  Check: Check TrxnManagerPruneAndDistributeIfRealtimeBuildFailover ordering in page_redo.cpp.
  Valid/Exception: Non-failover normal redo paths release items via DereferenceRedoItem normally.
- [PLC-DOM-005] VecHashJoin m_joinType synchronization: Adding a new join type to HashJoinTbl::SetJoinType requires updating cellPoint allocation, bindingFp, ResetNecessary, and endJoin.
  Check: Verify all four sites cover HASH_JOIN_RIGHT_ANTI_FULL.
  Valid/Exception: Standard INNER/LEFT hash joins do not allocate cellPoint.
- [PLC-DOM-006] External job ssh argument escaping: gs_job_manager.cpp must execute ssh via fork+execvp with QuoteShellArgument single-quote escaping rather than popen.
  Check: Verify no popen call remains in external job execution paths.
  Valid/Exception: Local internal SQL procedure jobs do not use ssh.

### Known Exclusions (Do NOT flag as bugs)
- EXEC_BACKEND unconditionally defined: openGauss builds always define EXEC_BACKEND on Linux.
- PGXC default macro: -DPGXC is enabled by default; distributed vs centralized is gated by ENABLE_MULTIPLE_NODES.
- Client COPY pq_getmessage(s, 0): Client COPY message framing intentionally relies on MaxAllocSize."""


def _get_claude_cli_version() -> str:
    claude_bin = shutil.which("claude") or "claude"
    try:
        proc = subprocess.run(
            [claude_bin, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
        return proc.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _collect_kb_hashes(knowledge_dir: Path | None, domain: str) -> dict[str, str]:
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    hashes: dict[str, str] = {}
    gpath = okf.resolve_pack_path(kdir / "global")
    if gpath is not None:
        hashes["L1_global"] = str(okf.load_knowledge_pack(gpath).get("content_sha256") or "")
    dpath = okf.resolve_pack_path(kdir / "domains" / domain)
    if dpath is not None:
        hashes[f"L2_{domain}"] = str(okf.load_knowledge_pack(dpath).get("content_sha256") or "")
    fdir = kdir / "files"
    if fdir.is_dir():
        for fp in okf.iter_l3_pack_paths(fdir):
            doc = okf.load_knowledge_pack(fp)
            doms = set(doc.get("domains") or ([doc.get("domain")] if doc.get("domain") else []))
            if domain in doms:
                hashes[f"L3_{doc.get('file', fp.stem)}"] = str(doc.get("content_sha256") or "")
    return hashes


def _extract_func_name(header: str) -> str:
    m = FUNC_NAME_RE.search(header or "")
    if not m:
        return ""
    raw = m.group(1)
    return raw.split("::")[-1]


def extract_commit_hunks(
    repo: Path, sha: str, rel_path: str, *, pre_fix: bool, stoplist: set[str]
) -> dict[str, Any]:
    """Extract ALL hunks, function names, and non-stopword changed tokens for a commit/file."""
    diff_text = common.run_git(repo, ["show", "--format=", "-U0", sha, "--", rel_path])
    hunks: list[dict[str, Any]] = []
    cur_hunk: dict[str, Any] | None = None
    all_changed_tokens: set[str] = set()

    for line in diff_text.splitlines():
        m = HUNK_RE.match(line)
        if m:
            if cur_hunk is not None:
                hunks.append(cur_hunk)
            old_start = int(m.group(1))
            old_span = int(m.group(2) if m.group(2) is not None else 1)
            new_start = int(m.group(3))
            new_span = int(m.group(4) if m.group(4) is not None else 1)
            header = m.group(5).strip()
            anchor = old_start if pre_fix else new_start
            span = max(1, old_span if pre_fix else new_span)
            cur_hunk = {
                "anchor": anchor,
                "span": span,
                "header": header,
                "function": _extract_func_name(header),
                "changed_tokens": set(),
            }
        elif cur_hunk is not None and line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
            toks = {t for t in common.extract_code_tokens(line[1:]) if t not in stoplist and len(t) >= 4}
            cur_hunk["changed_tokens"] |= toks
            all_changed_tokens |= toks

    if cur_hunk is not None:
        hunks.append(cur_hunk)

    if not hunks:
        raise ValueError(f"No hunks for {sha}:{rel_path}")

    for h in hunks:
        h["changed_tokens"] = sorted(h["changed_tokens"])[:20]

    functions = sorted({h["function"] for h in hunks if h["function"]})
    return {
        "hunks": hunks,
        "functions": functions,
        "changed_tokens": sorted(all_changed_tokens)[:30],
    }


def build_commit_excerpt(
    repo: Path,
    sha: str,
    rel_path: str,
    *,
    pre_fix: bool,
    context_radius: int = 40,
    max_window_lines: int = 180,
    stoplist: set[str] | None = None,
) -> dict[str, Any]:
    """Build a bounded code excerpt covering the most substantive hunk(s) without fix leakage."""
    stops = stoplist if stoplist is not None else common.load_symbol_stoplist()
    gt = extract_commit_hunks(repo, sha, rel_path, pre_fix=pre_fix, stoplist=stops)
    hunks = gt["hunks"]

    # Pick the hunk with the richest non-stopword diff tokens (avoids tiny rename hunks like hunks[0])
    primary = max(hunks, key=lambda h: (len(h["changed_tokens"]), h["span"], -h["anchor"]))
    rev = f"{sha}~1" if pre_fix else sha
    src_lines = common.run_git(repo, ["show", f"{rev}:{rel_path}"]).splitlines()

    # Expand window to cover all nearby hunks within max_window_lines around primary
    lo = primary["anchor"]
    hi = primary["anchor"] + primary["span"]
    for h in hunks:
        cand_lo = min(lo, h["anchor"])
        cand_hi = max(hi, h["anchor"] + h["span"])
        if cand_hi - cand_lo <= max_window_lines - 20:
            lo, hi = cand_lo, cand_hi

    start_line = max(1, lo - context_radius)
    end_line = min(len(src_lines), hi + context_radius)
    if end_line - start_line + 1 > max_window_lines:
        half = max_window_lines // 2
        center = (lo + hi) // 2
        start_line = max(1, center - half)
        end_line = min(len(src_lines), start_line + max_window_lines - 1)

    numbered = [f"{ln}: {src_lines[ln - 1]}" for ln in range(start_line, end_line + 1)]
    return {
        "rev": rev,
        "rel_path": rel_path,
        "start_line": start_line,
        "end_line": end_line,
        "code_excerpt": "\n".join(numbered),
        "hunks": hunks,
        "functions": gt["functions"],
        "changed_tokens": gt["changed_tokens"],
    }


def finding_matches_ground_truth(
    findings: list[dict[str, Any]],
    *,
    hunks: list[dict[str, Any]],
    functions: list[str],
    changed_tokens: list[str],
    stoplist: set[str],
) -> bool:
    """Multi-hunk, function-name-first, stoplist-filtered ground-truth matcher."""
    gt_funcs = {f.lower() for f in functions if f and len(f) >= 4}
    gt_tokens = {t.lower() for t in changed_tokens if t not in stoplist and len(t) >= 4}

    for f in findings:
        f_func = str(f.get("function") or "").split("::")[-1].strip().lower()
        f_text = f"{f.get('function', '')} {f.get('root_cause', '')}".lower()

        # 1) Check line overlap against ANY hunk in the commit (+/- 15 lines)
        lr = str(f.get("line_range") or "")
        nums = [int(x) for x in re.findall(r"\d+", lr)]
        any_hunk_hit = False
        for h in hunks:
            lo = int(h["anchor"]) - 15
            hi = int(h["anchor"]) + max(1, int(h["span"])) + 15
            if len(nums) >= 2 and not (nums[1] < lo or nums[0] > hi):
                any_hunk_hit = True
                break
            if len(nums) == 1 and lo <= nums[0] <= hi:
                any_hunk_hit = True
                break

        # 2) Exact normalized function-name match (strip Class:: prefix, no substring matching)
        func_hit = bool(f_func and f_func in gt_funcs)

        # 3) Non-stopword semantic token match
        tok_hits = sum(1 for t in gt_tokens if t in f_text)

        if any_hunk_hit and (func_hit or tok_hits >= 1 or not gt_tokens):
            return True
    return False


def run_single_arm(
    *,
    excerpt: dict[str, Any],
    knowledge_text: str,
    stoplist: set[str],
    model: str | None = None,
) -> dict[str, Any]:
    ksec = f"\n{knowledge_text}\n" if knowledge_text.strip() else ""
    prompt = REVIEW_PROMPT.format(
        rel_path=excerpt["rel_path"],
        knowledge_section=ksec,
        start_line=excerpt["start_line"],
        end_line=excerpt["end_line"],
        code_excerpt=excerpt["code_excerpt"],
    )
    last_err = ""
    env: dict[str, Any] = {}
    findings: list[dict[str, Any]] = []
    parse_ok = False

    for _attempt in range(2):
        try:
            env = common.invoke_claude_cli(
                prompt, model=model, timeout_sec=180, max_turns=1, disable_tools=True
            )
            parsed = common.extract_json_object(env["result"])
            findings = list(parsed.get("findings") or [])
            parse_ok = True
            last_err = ""
            break
        except Exception as exc:
            last_err = str(exc)

    hit = (
        finding_matches_ground_truth(
            findings,
            hunks=excerpt["hunks"],
            functions=excerpt["functions"],
            changed_tokens=excerpt["changed_tokens"],
            stoplist=stoplist,
        )
        if parse_ok
        else False
    )
    cited = sorted({cid for f in findings for cid in (f.get("cited_knowledge_ids") or []) if cid})
    return {
        "parse_ok": parse_ok,
        "error": last_err,
        "hit_gt": hit,
        "finding_count": len(findings),
        "cited_knowledge_ids": cited,
        "findings": findings,
        "usage": env.get("usage") or {},
        "model_usage": env.get("model_usage") or {},
        "cost_usd": float(env.get("total_cost_usd") or 0.0),
        "duration_ms": int(env.get("duration_ms") or 0),
    }


def _summarize_totals(cases: list[dict[str, Any]], negatives: list[dict[str, Any]]) -> dict[str, Any]:
    t = {
        "A_hits": 0, "A_valid_trials": 0, "A_parse_errors": 0, "A_cost": 0.0,
        "B_hits": 0, "B_valid_trials": 0, "B_parse_errors": 0, "B_cost": 0.0, "B_cited_trials": 0,
        "C_hits": 0, "C_valid_trials": 0, "C_parse_errors": 0, "C_cost": 0.0,
        "B_gt_A_cases": 0, "A_gt_B_cases": 0,
        "B_gt_C_cases": 0, "C_gt_B_cases": 0,
        "neg_A_total_findings": 0, "neg_B_total_findings": 0,
        "neg_A_site_fp": 0, "neg_B_site_fp": 0, "neg_cases": len(negatives),
    }
    for c in cases:
        for prefix, key in (("A", "arm_A"), ("B", "arm_B"), ("C", "arm_C")):
            runs = c.get(key) or []
            for r in runs:
                ok = r.get("parse_ok", True)
                if not ok:
                    t[f"{prefix}_parse_errors"] += 1
                else:
                    t[f"{prefix}_valid_trials"] += 1
                    if r.get("hit_gt"):
                        t[f"{prefix}_hits"] += 1
                t[f"{prefix}_cost"] += float(r.get("cost_usd") or 0.0)
                if prefix == "B" and r.get("cited_knowledge_ids"):
                    t["B_cited_trials"] += 1
        ah = sum(1 for r in (c.get("arm_A") or []) if r.get("parse_ok", True) and r.get("hit_gt"))
        bh = sum(1 for r in (c.get("arm_B") or []) if r.get("parse_ok", True) and r.get("hit_gt"))
        ch = sum(1 for r in (c.get("arm_C") or []) if r.get("parse_ok", True) and r.get("hit_gt"))
        if bh > ah:
            t["B_gt_A_cases"] += 1
        elif ah > bh:
            t["A_gt_B_cases"] += 1
        if c.get("arm_C"):
            if bh > ch:
                t["B_gt_C_cases"] += 1
            elif ch > bh:
                t["C_gt_B_cases"] += 1

    for n in negatives:
        t["neg_A_total_findings"] += int(n.get("arm_A_finding_count") or 0)
        t["neg_B_total_findings"] += int(n.get("arm_B_finding_count", n.get("finding_count") or 0))
        if n.get("arm_A_site_fp"):
            t["neg_A_site_fp"] += 1
        if n.get("arm_B_site_fp", n.get("post_fix_false_alarm_on_fixed_site")):
            t["neg_B_site_fp"] += 1

    for k in ("A_cost", "B_cost", "C_cost"):
        t[k] = round(t[k], 6)
    return t


def rescore_existing_report(eval_path: Path, repo: Path, out_path: Path | None = None) -> dict[str, Any]:
    """Recompute hit_gt and totals on an existing eval JSON using multi-hunk + stoplist scoring."""
    doc = common.load_json(eval_path)
    stoplist = common.load_symbol_stoplist()
    for c in doc.get("holdout_cases") or []:
        sha = str(c["commit"])
        rel = str(c["file"])
        gt = extract_commit_hunks(repo, sha, rel, pre_fix=True, stoplist=stoplist)
        c["gt_functions"] = gt["functions"]
        c["gt_hunk_count"] = len(gt["hunks"])
        for arm_key, label_key in (("arm_A", "arm_A_hits"), ("arm_B", "arm_B_hits"), ("arm_C", "arm_C_placebo_hits")):
            runs = c.get(arm_key) or []
            for r in runs:
                r["hit_gt"] = finding_matches_ground_truth(
                    list(r.get("findings") or []),
                    hunks=gt["hunks"],
                    functions=gt["functions"],
                    changed_tokens=gt["changed_tokens"],
                    stoplist=stoplist,
                )
            if runs:
                valid = [r for r in runs if r.get("parse_ok", True)]
                hits = sum(1 for r in valid if r["hit_gt"])
                c[label_key] = f"{hits}/{len(valid)}"

    doc["rescored_with"] = "v2_multi_hunk_stoplist"
    doc["totals"] = _summarize_totals(doc.get("holdout_cases") or [], doc.get("post_fix_negatives") or [])
    if out_path:
        common.atomic_write_json(out_path, doc)
    return doc


def evaluate_holdout(
    *,
    split_path: Path,
    repo: Path,
    knowledge_dir: Path | None = None,
    k: int = 3,
    max_cases: int = 5,
    max_negatives: int = 3,
    model: str | None = None,
    max_workers: int = 3,
) -> dict[str, Any]:
    split = common.load_json(split_path)
    domain = str(split["domain"])
    stoplist = common.load_symbol_stoplist()
    holdout_items = list(split.get("holdout") or [])[:max_cases]

    observed_models: set[str] = set()

    def _run_case(item: dict[str, Any]) -> dict[str, Any]:
        sha = str(item["commit"])
        rel = str(item["files"][0])
        excerpt_pre = build_commit_excerpt(repo, sha, rel, pre_fix=True, stoplist=stoplist)
        routed = router.route_knowledge(
            mode="dev", files=[rel], domain=domain, knowledge_dir=knowledge_dir
        )
        kb_text = router.render_prompt_context(routed)

        # Unconditional paired A / B / C across ALL holdout cases (trial-level parallelism)
        jobs: list[tuple[str, str]] = (
            [("A", "")] * k
            + [("B", kb_text)] * k
            + [("C", PLACEBO_KNOWLEDGE)] * k
        )
        if max_workers > 1:
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
                futs = [
                    (arm_name, pool.submit(run_single_arm, excerpt=excerpt_pre, knowledge_text=ktxt, stoplist=stoplist, model=model))
                    for arm_name, ktxt in jobs
                ]
                arm_map: dict[str, list[dict[str, Any]]] = {"A": [], "B": [], "C": []}
                for arm_name, fut in futs:
                    arm_map[arm_name].append(fut.result())
        else:
            arm_map = {"A": [], "B": [], "C": []}
            for arm_name, ktxt in jobs:
                arm_map[arm_name].append(
                    run_single_arm(excerpt=excerpt_pre, knowledge_text=ktxt, stoplist=stoplist, model=model)
                )
        arm_a, arm_b, arm_c = arm_map["A"], arm_map["B"], arm_map["C"]

        for r in arm_a + arm_b + arm_c:
            for mname in (r.get("model_usage") or {}).keys():
                observed_models.add(mname)

        def _fmt_hits(runs: list[dict[str, Any]]) -> str:
            valid = [r for r in runs if r.get("parse_ok", True)]
            return f"{sum(1 for r in valid if r['hit_gt'])}/{len(valid)}"

        print(
            f"[{domain}] {sha[:10]} ({rel.split('/')[-1]}): A={_fmt_hits(arm_a)} B={_fmt_hits(arm_b)} C={_fmt_hits(arm_c)}",
            file=sys.stderr,
            flush=True,
        )
        return {
            "id": item["id"],
            "commit": sha[:10],
            "commit_date": item.get("commit_date", ""),
            "subject": item.get("subject", ""),
            "file": rel,
            "gt_functions": excerpt_pre["functions"],
            "gt_hunk_count": len(excerpt_pre["hunks"]),
            "routed_counts": routed["counts"],
            "arm_A_hits": _fmt_hits(arm_a),
            "arm_B_hits": _fmt_hits(arm_b),
            "arm_C_placebo_hits": _fmt_hits(arm_c),
            "arm_A": arm_a,
            "arm_B": arm_b,
            "arm_C": arm_c,
        }

    results = [_run_case(item) for item in holdout_items]

    # Paired A/B post-fix negative controls (reports total finding_count + site FP)
    negatives: list[dict[str, Any]] = []
    for item in holdout_items[:max_negatives]:
        sha = str(item["commit"])
        rel = str(item["files"][0])
        excerpt_post = build_commit_excerpt(repo, sha, rel, pre_fix=False, stoplist=stoplist)
        routed = router.route_knowledge(
            mode="dev", files=[rel], domain=domain, knowledge_dir=knowledge_dir
        )
        kb_text = router.render_prompt_context(routed)
        r_a = run_single_arm(excerpt=excerpt_post, knowledge_text="", stoplist=stoplist, model=model)
        r_b = run_single_arm(excerpt=excerpt_post, knowledge_text=kb_text, stoplist=stoplist, model=model)
        negatives.append({
            "id": item["id"],
            "commit": sha[:10],
            "file": rel,
            "arm_A_finding_count": r_a["finding_count"],
            "arm_A_site_fp": r_a["hit_gt"],
            "arm_B_finding_count": r_b["finding_count"],
            "arm_B_site_fp": r_b["hit_gt"],
            "arm_B_cited_knowledge_ids": r_b["cited_knowledge_ids"],
        })

    totals = _summarize_totals(results, negatives)
    return {
        "schema_version": 2,
        "domain": domain,
        "k": k,
        "provenance": {
            "run_date_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "claude_cli_version": _get_claude_cli_version(),
            "requested_model": model or "claude-cli-default",
            "observed_models": sorted(observed_models),
            "prompt_sha256": common.sha256_text(REVIEW_PROMPT),
            "placebo_sha256": common.sha256_text(PLACEBO_KNOWLEDGE),
            "kb_manifest_hashes": _collect_kb_hashes(knowledge_dir, domain),
            "split_path": str(split_path),
            "acceptance_gate": "B_hits > max(A_hits, C_hits) AND B_gt_C_cases > C_gt_B_cases AND B_cited_trials > 0 AND neg_B_total_findings <= neg_A_total_findings",
        },
        "totals": totals,
        "holdout_cases": results,
        "post_fix_negatives": negatives,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run paired Claude CLI A/B/C evaluation or offline rescore.")
    parser.add_argument("--rescore", type=Path, default=None, help="Offline rescore an existing eval JSON")
    parser.add_argument("--split", type=Path, default=None)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--max-cases", type=int, default=5)
    parser.add_argument("--max-negatives", type=int, default=3)
    parser.add_argument("--model", default=None)
    parser.add_argument("--max-workers", type=int, default=3)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.rescore:
        rep = rescore_existing_report(args.rescore, args.repo, out_path=args.out)
        print(json.dumps({"rescored": str(args.rescore), "totals": rep["totals"]}, ensure_ascii=False, indent=2))
        return 0

    if not args.split:
        parser.error("--split is required unless --rescore is used")

    rep = evaluate_holdout(
        split_path=args.split,
        repo=args.repo,
        knowledge_dir=args.knowledge_dir,
        k=args.k,
        max_cases=args.max_cases,
        max_negatives=args.max_negatives,
        model=args.model,
        max_workers=args.max_workers,
    )
    if args.out:
        common.atomic_write_json(args.out, rep)
    print(json.dumps({"totals": rep["totals"], "out": str(args.out) if args.out else None}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
