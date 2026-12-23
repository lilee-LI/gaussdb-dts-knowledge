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
import incidents
import okf  # noqa: E402
import router  # noqa: E402

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\s*(.*)$")
FUNC_NAME_RE = re.compile(r"([A-Za-z_~][A-Za-z0-9_:]*)\s*\(")

REVIEW_PROMPT = """You are a senior GaussDB/openGauss C++ kernel code reviewer.
Review ONLY the source code excerpt below from `{rel_path}` and report ONLY real, concrete kernel bugs (correctness, memory safety, concurrency, privilege/security, or broken invariants).
Do NOT speculate or report style issues. Return an empty `findings` list if the code looks sound.
Do NOT invoke any tools, shell commands, or emit XML/DSML tool tags; base your review strictly on the excerpt below and output ONLY the JSON object.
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
    runner: str | None = None,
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
            env = common.invoke_llm(
                prompt, runner=runner, model=model, timeout_sec=180, max_turns=1, disable_tools=True
            )
            parsed = common.extract_json_object(env["result"])
            if not isinstance(parsed.get("findings"), list) or not all(isinstance(f, dict) for f in parsed["findings"]):
                raise ValueError("malformed_findings")
            findings = parsed["findings"]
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
        "site_findings": _site_findings(findings, excerpt, stoplist),
        "cited_knowledge_ids": cited,
        "findings": findings,
        "usage": env.get("usage") or {},
        "model_usage": env.get("model_usage") or {},
        "cost_usd": float(env.get("total_cost_usd") or 0.0),
        "duration_ms": int(env.get("duration_ms") or 0),
    }


def _training_files(kdir, domain):
    path = okf.resolve_pack_path(kdir / "domains" / domain)
    ids = set(okf.load_knowledge_pack(path).get("evidence_ids", [])) if path else set()
    return {p.replace("\\", "/").lstrip("./") for r in incidents.records(kdir)
            if r["id"] in ids for p in r.get("files", [])}


def _check_split(kdir, split, holdout):
    rows = incidents.records(kdir)
    train = [dict(r, id=f"train:{n}") for n, r in enumerate([*rows, *split.get("train", [])])]
    test = [dict(r, id=f"holdout:{n}") for n, r in enumerate(holdout)]
    ids = incidents.identities(train + test)
    seen = {ids[r["id"]] for r in train}
    for r in test:
        if ids[r["id"]] in seen:
            raise ValueError("Held-out incident repeats or overlaps training: " + r["commit"][:10])
        if r.get("commit_date", "") < split.get("cutoff_date", ""):
            raise ValueError("Held-out incident precedes the cutoff")
        seen.add(ids[r["id"]])


def _valid_kb_ids(routed):
    return sorted({it["id"] for sec in ("L1_global", "L2_domain", "L3_file", "exclusions")
                   for it in routed.get(sec, []) if it.get("id")})


def review_key(commit, path, finding):
    return incidents.digest([commit[:10], path, finding.get("line_range"), finding.get("function"),
                             finding.get("root_cause")])


def score_causes(cases, reviews=None):
    """A location hit only nominates a claim. Judge exact claims independently of arm."""
    reviews = reviews or {}
    queue = {}
    for case in cases:
        valid = set(case.get("valid_knowledge_ids", []))
        for arm in ("arm_A", "arm_B", "arm_C"):
            for run in case.get(arm, []):
                run["cause_hit"] = False
                run["cause_citations"] = []
                run["review_pending"] = False
                if not run.get("parse_ok") or not run.get("hit_gt"):
                    continue
                for f in run.get("site_findings", []):
                    key = review_key(case["commit"], case["file"], f)
                    queue[key] = {"commit": case["commit"], "file": case["file"], "subject": case.get("subject"),
                                  "finding": {k: f.get(k) for k in ("function", "line_range", "root_cause")}}
                    verdict = reviews.get(key, {})
                    if type(verdict.get("correct")) is not bool or not str(verdict.get("reason") or "").strip():
                        run["review_pending"] = True
                    elif verdict["correct"]:
                        run["cause_hit"] = True
                        if arm == "arm_B":
                            cited = set(f.get("cited_knowledge_ids", [])) & valid
                            run["cause_citations"] = sorted(set(run["cause_citations"]) | cited)
    return queue


def _site_findings(findings, gt, stoplist):
    return [f for f in findings if finding_matches_ground_truth([f], hunks=gt["hunks"],
            functions=gt["functions"], changed_tokens=gt["changed_tokens"], stoplist=stoplist)]


def _summarize_totals(
    cases: list[dict[str, Any]],
    negatives: list[dict[str, Any]],
    *,
    trained_files: set[str] | None = None,
) -> dict[str, Any]:
    t = {
        "A_hits": 0, "A_valid_trials": 0, "A_parse_errors": 0, "A_cost": 0.0,
        "B_hits": 0, "B_valid_trials": 0, "B_parse_errors": 0, "B_cost": 0.0, "B_cited_trials": 0,
        "C_hits": 0, "C_valid_trials": 0, "C_parse_errors": 0, "C_cost": 0.0,
        "paired_valid_trials": 0, "paired_A_hits": 0, "paired_B_hits": 0, "paired_C_hits": 0,
        "in_scope_paired_trials": 0, "in_scope_A_hits": 0, "in_scope_B_hits": 0, "in_scope_C_hits": 0,
        "cause_A_hits": 0, "cause_B_hits": 0, "cause_C_hits": 0,
        "cause_pending": 0, "cause_cited_unique_wins": 0, "negative_valid_pairs": 0,
        "B_gt_A_cases": 0, "A_gt_B_cases": 0,
        "B_gt_C_cases": 0, "C_gt_B_cases": 0,
        "neg_A_total_findings": 0, "neg_B_total_findings": 0,
        "neg_A_site_fp": 0, "neg_B_site_fp": 0, "neg_cases": len(negatives),
    }
    in_scope_set = trained_files or set()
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


        runs_a = c.get("arm_A") or []
        runs_b = c.get("arm_B") or []
        runs_c = c.get("arm_C") or []
        n_paired = min(len(runs_a), len(runs_b), len(runs_c))
        pah = pbh = pch = 0
        c_file = str(c.get("file") or "").replace("\\", "/").lstrip("./")
        is_in_scope = bool(in_scope_set and c_file in in_scope_set)
        for idx in range(n_paired):
            ra, rb = runs_a[idx], runs_b[idx]
            rc = runs_c[idx]
            if ra.get("parse_ok", True) and rb.get("parse_ok", True) and rc.get("parse_ok", True):
                t["paired_valid_trials"] += 1
                for label, run in zip("ABC", (ra, rb, rc)):
                    t[f"cause_{label}_hits"] += int(bool(run.get("cause_hit")))
                    t["cause_pending"] += int(run.get("review_pending", bool(run.get("hit_gt"))))
                if rb.get("cited_knowledge_ids"):
                    t["B_cited_trials"] += 1
                if rb.get("cause_hit") and rb.get("cause_citations") and not (ra.get("cause_hit") or rc.get("cause_hit")):
                    t["cause_cited_unique_wins"] += 1
                ah_i = 1 if ra.get("hit_gt") else 0
                bh_i = 1 if rb.get("hit_gt") else 0
                ch_i = 1 if rc.get("hit_gt") else 0
                t["paired_A_hits"] += ah_i
                t["paired_B_hits"] += bh_i
                t["paired_C_hits"] += ch_i
                pah += ah_i
                pbh += bh_i
                pch += ch_i
                if is_in_scope:
                    t["in_scope_paired_trials"] += 1
                    t["in_scope_A_hits"] += ah_i
                    t["in_scope_B_hits"] += bh_i
                    t["in_scope_C_hits"] += ch_i
        if pbh > pah:
            t["B_gt_A_cases"] += 1
        elif pah > pbh:
            t["A_gt_B_cases"] += 1
        if runs_c:
            if pbh > pch:
                t["B_gt_C_cases"] += 1
            elif pch > pbh:
                t["C_gt_B_cases"] += 1

    for n in negatives:
        if not n.get("paired_parse_ok", False):
            continue
        t["negative_valid_pairs"] += 1
        t["neg_A_total_findings"] += int(n.get("arm_A_finding_count") or 0)
        t["neg_B_total_findings"] += int(n.get("arm_B_finding_count", n.get("finding_count") or 0))
        if n.get("arm_A_site_fp"):
            t["neg_A_site_fp"] += 1
        if n.get("arm_B_site_fp", n.get("post_fix_false_alarm_on_fixed_site")):
            t["neg_B_site_fp"] += 1

    for k in ("A_cost", "B_cost", "C_cost"):
        t[k] = round(t[k], 6)
    return t


def evaluate_acceptance_gate(totals: dict[str, Any]) -> dict[str, Any]:
    """Strict paired-valid acceptance gate: B can never win GO due to Arm A parse errors."""
    use_paired = totals.get("paired_valid_trials", 0) > 0
    checks = {
        "complete_pairs": use_paired,
        "B_beats_A_and_C_hits": totals["paired_B_hits"] > max(totals["paired_A_hits"], totals["paired_C_hits"]),
        "B_beats_C_cases": totals["B_gt_C_cases"] > totals["C_gt_B_cases"],
        "all_site_claims_reviewed": totals["cause_pending"] == 0,
        "B_beats_A_and_C_causes": totals["cause_B_hits"] > max(totals["cause_A_hits"], totals["cause_C_hits"]),
        "B_has_verified_citations": totals["cause_cited_unique_wins"] > 0,
        "negative_pairs_complete": 0 < totals["negative_valid_pairs"] == totals["neg_cases"],
        "B_no_extra_negative_fp": (totals["neg_B_total_findings"] <= totals["neg_A_total_findings"]
                                   and totals["neg_B_site_fp"] <= totals["neg_A_site_fp"]),
    }
    return {
        "verdict": "GO" if all(checks.values()) else "NO-GO",
        "paired_only": use_paired,
        "checks": checks,
    }


def rescore_existing_report(eval_path: Path, repo: Path, out_path: Path | None = None, *, reviews=None) -> dict[str, Any]:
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
                r["site_findings"] = _site_findings(r.get("findings", []), gt, stoplist)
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

    doc["rescored_with"] = "v5_claim_review"
    doc.setdefault("provenance", {})["acceptance_gate"] = "v5_paired_location_and_independent_cause_review"
    if reviews is None:
        reviews = doc.get("adjudications", {})
    doc["review_queue"] = score_causes(doc["holdout_cases"], reviews)
    doc["adjudications"] = {k: v for k, v in (reviews or {}).items() if k in doc["review_queue"]}
    doc["totals"] = _summarize_totals(doc["holdout_cases"], doc.get("post_fix_negatives") or [],
        trained_files=set(doc.get("provenance", {}).get("trained_files", [])))
    doc["gate"] = evaluate_acceptance_gate(doc["totals"])
    if out_path:
        common.atomic_write_json(out_path, doc)
    return doc


def prepare_blind_eval_tasks(
    *,
    split_path: Path,
    repo: Path,
    knowledge_dir: Path | None = None,
    k: int = 2,
    max_cases: int = 5,
    max_negatives: int = 3,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build leak-free blind A/B/C review tasks (0 LLM calls) for any host agent to execute.

    Returns (blind_tasks_doc, ground_truth_doc). `blind_tasks_doc` intentionally omits
    commit SHAs, subjects, and ground-truth hunks/functions so the reviewing agent cannot peek.
    """
    split = common.load_json(split_path)
    domain = str(split["domain"])
    stoplist = common.load_symbol_stoplist()
    holdout_items = list(split.get("holdout") or [])[:max_cases]
    _check_split(knowledge_dir or common.KNOWLEDGE_DIR, split, holdout_items)

    tasks: list[dict[str, Any]] = []
    gt_cases: list[dict[str, Any]] = []
    gt_negatives: list[dict[str, Any]] = []

    for idx, item in enumerate(holdout_items, start=1):
        sha = str(item["commit"])
        rel = str(item["files"][0])
        excerpt_pre = build_commit_excerpt(repo, sha, rel, pre_fix=True, stoplist=stoplist)
        routed = router.route_knowledge(mode="dev", files=[rel], domain=domain, knowledge_dir=knowledge_dir)
        kb_text = router.render_prompt_context(routed)
        valid_ids = _valid_kb_ids(routed)

        case_key = f"case_{idx:02d}"
        task_ids: dict[str, list[str]] = {"A": [], "B": [], "C": []}
        for arm_name, ktxt in (("A", ""), ("B", kb_text), ("C", PLACEBO_KNOWLEDGE)):
            ksec = f"\n{ktxt}\n" if ktxt.strip() else ""
            prompt = REVIEW_PROMPT.format(
                rel_path=excerpt_pre["rel_path"],
                knowledge_section=ksec,
                start_line=excerpt_pre["start_line"],
                end_line=excerpt_pre["end_line"],
                code_excerpt=excerpt_pre["code_excerpt"],
            )
            for trial in range(1, k + 1):
                tid = f"{case_key}_{arm_name}_t{trial}"
                task_ids[arm_name].append(tid)
                tasks.append({
                    "task_id": tid,
                    "blind_group": case_key,
                    "arm": arm_name,
                    "trial": trial,
                    "prompt": prompt,
                })

        gt_cases.append({
            "case_key": case_key,
            "id": item["id"],
            "commit": sha[:10],
            "commit_date": item.get("commit_date", ""),
            "subject": item.get("subject", ""),
            "file": rel,
            "hunks": excerpt_pre["hunks"],
            "functions": excerpt_pre["functions"],
            "changed_tokens": excerpt_pre["changed_tokens"],
            "routed_counts": routed["counts"],
            "valid_knowledge_ids": valid_ids,
            "task_ids": task_ids,
        })

    for idx, item in enumerate(holdout_items[:max_negatives], start=1):
        sha = str(item["commit"])
        rel = str(item["files"][0])
        excerpt_post = build_commit_excerpt(repo, sha, rel, pre_fix=False, stoplist=stoplist)
        routed = router.route_knowledge(mode="dev", files=[rel], domain=domain, knowledge_dir=knowledge_dir)
        kb_text = router.render_prompt_context(routed)
        valid_ids = _valid_kb_ids(routed)

        neg_key = f"neg_{idx:02d}"
        neg_tids: dict[str, str] = {}
        for arm_name, ktxt in (("neg_A", ""), ("neg_B", kb_text)):
            ksec = f"\n{ktxt}\n" if ktxt.strip() else ""
            prompt = REVIEW_PROMPT.format(
                rel_path=excerpt_post["rel_path"],
                knowledge_section=ksec,
                start_line=excerpt_post["start_line"],
                end_line=excerpt_post["end_line"],
                code_excerpt=excerpt_post["code_excerpt"],
            )
            tid = f"{neg_key}_{arm_name}"
            neg_tids[arm_name] = tid
            tasks.append({
                "task_id": tid,
                "blind_group": neg_key,
                "arm": arm_name,
                "trial": 1,
                "prompt": prompt,
            })

        gt_negatives.append({
            "neg_key": neg_key,
            "id": item["id"],
            "commit": sha[:10],
            "file": rel,
            "hunks": excerpt_post["hunks"],
            "functions": excerpt_post["functions"],
            "changed_tokens": excerpt_post["changed_tokens"],
            "valid_knowledge_ids": valid_ids,
            "task_ids": neg_tids,
        })

    provenance = {
        "prepared_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "trained_files": sorted(_training_files(knowledge_dir or common.KNOWLEDGE_DIR, domain)),
        "domain": domain,
        "k": k,
        "prompt_sha256": common.sha256_text(REVIEW_PROMPT),
        "placebo_sha256": common.sha256_text(PLACEBO_KNOWLEDGE),
        "kb_manifest_hashes": _collect_kb_hashes(knowledge_dir, domain),
        "split_path": str(split_path),
    }
    tasks_doc = {
        "schema_version": 2,
        "protocol": "agent_agnostic_blind_abc_v1",
        "instructions": (
            "Execute each task independently with NO shared context between tasks and NO access to "
            "git history or ground truth. Save results as {\"agent\": \"<your-agent-name>\", "
            "\"responses\": {\"<task_id>\": {\"findings\": [...]}}}."
        ),
        "domain": domain,
        "task_count": len(tasks),
        "tasks": tasks,
    }
    gt_doc = {
        "schema_version": 2,
        "domain": domain,
        "k": k,
        "provenance": provenance,
        "holdout_cases": gt_cases,
        "post_fix_negatives": gt_negatives,
    }
    return tasks_doc, gt_doc


def score_blind_responses(
    *,
    responses_doc: dict[str, Any],
    gt_doc: dict[str, Any],
    reviews=None,
) -> dict[str, Any]:
    """Deterministically score agent-produced A/B/C responses against ground truth (0 LLM calls)."""
    stoplist = common.load_symbol_stoplist()
    raw_map: dict[str, Any] = {}
    if isinstance(responses_doc.get("responses"), dict):
        raw_map = dict(responses_doc["responses"])
    elif isinstance(responses_doc.get("responses"), list):
        for entry in responses_doc["responses"]:
            if isinstance(entry, dict) and entry.get("task_id"):
                raw_map[str(entry["task_id"])] = entry

    def _eval_one(tid: str, gt_entry: dict[str, Any], *, verify_citations: bool) -> dict[str, Any]:
        payload = raw_map.get(tid)
        if payload is None:
            return {"task_id": tid, "parse_ok": False, "error": "missing_response", "hit_gt": False, "finding_count": 0, "cited_knowledge_ids": [], "findings": []}
        if isinstance(payload, str):
            try:
                payload = common.extract_json_object(payload)
            except Exception as exc:
                return {"task_id": tid, "parse_ok": False, "error": str(exc), "hit_gt": False, "finding_count": 0, "cited_knowledge_ids": [], "findings": []}
        if not isinstance(payload, dict) or not isinstance(payload.get("findings"), list):
            return {"task_id": tid, "parse_ok": False, "error": "malformed_findings", "hit_gt": False, "finding_count": 0, "cited_knowledge_ids": [], "findings": []}

        findings = list(payload["findings"])
        if not all(isinstance(f, dict) for f in findings):
            return {"task_id": tid, "parse_ok": False, "error": "invalid_finding", "hit_gt": False,
                    "finding_count": 0, "cited_knowledge_ids": [], "findings": []}
        hit = finding_matches_ground_truth(
            findings,
            hunks=gt_entry["hunks"],
            functions=gt_entry["functions"],
            changed_tokens=gt_entry["changed_tokens"],
            stoplist=stoplist,
        )
        valid_ids = set(gt_entry.get("valid_knowledge_ids") or [])
        raw_cited = sorted({str(cid) for f in findings for cid in (f.get("cited_knowledge_ids") or []) if cid})
        cited = [cid for cid in raw_cited if (not verify_citations or cid in valid_ids)]
        return {
            "task_id": tid,
            "parse_ok": True,
            "error": "",
            "hit_gt": hit,
            "finding_count": len(findings),
            "cited_knowledge_ids": cited,
            "site_findings": _site_findings(findings, gt_entry, stoplist),
            "fabricated_citations": [cid for cid in raw_cited if verify_citations and cid not in valid_ids],
            "findings": findings,
        }

    scored_cases: list[dict[str, Any]] = []
    for gc in gt_doc.get("holdout_cases") or []:
        arm_a = [_eval_one(tid, gc, verify_citations=False) for tid in gc["task_ids"]["A"]]
        arm_b = [_eval_one(tid, gc, verify_citations=True) for tid in gc["task_ids"]["B"]]
        arm_c = [_eval_one(tid, gc, verify_citations=False) for tid in gc["task_ids"]["C"]]

        def _fmt(runs: list[dict[str, Any]]) -> str:
            valid = [r for r in runs if r["parse_ok"]]
            return f"{sum(1 for r in valid if r['hit_gt'])}/{len(valid)}"

        scored_cases.append({
            "id": gc["id"],
            "commit": gc["commit"],
            "commit_date": gc.get("commit_date", ""),
            "subject": gc.get("subject", ""),
            "file": gc["file"],
            "valid_knowledge_ids": gc.get("valid_knowledge_ids", []),
            "gt_functions": gc["functions"],
            "gt_hunk_count": len(gc["hunks"]),
            "routed_counts": gc.get("routed_counts") or {},
            "arm_A_hits": _fmt(arm_a),
            "arm_B_hits": _fmt(arm_b),
            "arm_C_placebo_hits": _fmt(arm_c),
            "arm_A": arm_a,
            "arm_B": arm_b,
            "arm_C": arm_c,
        })

    scored_negatives: list[dict[str, Any]] = []
    for gn in gt_doc.get("post_fix_negatives") or []:
        ra = _eval_one(gn["task_ids"]["neg_A"], gn, verify_citations=False)
        rb = _eval_one(gn["task_ids"]["neg_B"], gn, verify_citations=True)
        scored_negatives.append({
            "id": gn["id"],
            "commit": gn["commit"],
            "file": gn["file"],
            "paired_parse_ok": ra["parse_ok"] and rb["parse_ok"],
            "arm_A_finding_count": ra["finding_count"],
            "arm_A_site_fp": ra["hit_gt"],
            "arm_B_finding_count": rb["finding_count"],
            "arm_B_site_fp": rb["hit_gt"],
            "arm_B_cited_knowledge_ids": rb["cited_knowledge_ids"],
        })

    queue = score_causes(scored_cases, reviews)
    totals = _summarize_totals(scored_cases, scored_negatives, trained_files=set(gt_doc["provenance"].get("trained_files", [])))
    gate = evaluate_acceptance_gate(totals)
    return {
        "schema_version": 2,
        "domain": gt_doc["domain"],
        "k": gt_doc["k"],
        "agent": str(responses_doc.get("agent") or "unknown_agent"),
        "provenance": dict(gt_doc.get("provenance") or {}, scored_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),
        "gate": gate,
        "totals": totals,
        "holdout_cases": scored_cases,
        "review_queue": queue,
        "adjudications": {k: v for k, v in (reviews or {}).items() if k in queue},
        "post_fix_negatives": scored_negatives,
    }


def evaluate_holdout(
    *,
    split_path: Path,
    repo: Path,
    knowledge_dir: Path | None = None,
    k: int = 3,
    max_cases: int = 5,
    max_negatives: int = 3,
    model: str | None = None,
    runner: str | None = None,
    max_workers: int = 3,
) -> dict[str, Any]:
    split = common.load_json(split_path)
    domain = str(split["domain"])
    stoplist = common.load_symbol_stoplist()
    holdout_items = list(split.get("holdout") or [])[:max_cases]
    _check_split(knowledge_dir or common.KNOWLEDGE_DIR, split, holdout_items)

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
                    (arm_name, pool.submit(run_single_arm, excerpt=excerpt_pre, knowledge_text=ktxt, stoplist=stoplist, model=model, runner=runner))
                    for arm_name, ktxt in jobs
                ]
                arm_map: dict[str, list[dict[str, Any]]] = {"A": [], "B": [], "C": []}
                for arm_name, fut in futs:
                    arm_map[arm_name].append(fut.result())
        else:
            arm_map = {"A": [], "B": [], "C": []}
            for arm_name, ktxt in jobs:
                arm_map[arm_name].append(
                    run_single_arm(excerpt=excerpt_pre, knowledge_text=ktxt, stoplist=stoplist, model=model, runner=runner)
                )
        arm_a, arm_b, arm_c = arm_map["A"], arm_map["B"], arm_map["C"]
        valid_ids = _valid_kb_ids(routed)
        for run in arm_b:
            cited = set(run["cited_knowledge_ids"])
            run["fabricated_citations"] = sorted(cited - set(valid_ids))
            run["cited_knowledge_ids"] = sorted(cited & set(valid_ids))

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
            "valid_knowledge_ids": valid_ids,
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
        r_a = run_single_arm(excerpt=excerpt_post, knowledge_text="", stoplist=stoplist, model=model, runner=runner)
        r_b = run_single_arm(excerpt=excerpt_post, knowledge_text=kb_text, stoplist=stoplist, model=model, runner=runner)
        negatives.append({
            "id": item["id"],
            "commit": sha[:10],
            "file": rel,
            "paired_parse_ok": r_a["parse_ok"] and r_b["parse_ok"],
            "arm_A_finding_count": r_a["finding_count"],
            "arm_A_site_fp": r_a["hit_gt"],
            "arm_B_finding_count": r_b["finding_count"],
            "arm_B_site_fp": r_b["hit_gt"],
            "arm_B_cited_knowledge_ids": r_b["cited_knowledge_ids"],
        })

    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    trained_files = _training_files(kdir, domain)
    queue = score_causes(results)
    totals = _summarize_totals(results, negatives, trained_files=trained_files)
    gate = evaluate_acceptance_gate(totals)
    return {
        "schema_version": 2,
        "domain": domain,
        "k": k,
        "provenance": {
            "run_date_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "runner": runner or "claude_cli",
            "claude_cli_version": _get_claude_cli_version() if not runner else "n/a",
            "requested_model": model or "default",
            "observed_models": sorted(observed_models),
            "prompt_sha256": common.sha256_text(REVIEW_PROMPT),
            "placebo_sha256": common.sha256_text(PLACEBO_KNOWLEDGE),
            "kb_manifest_hashes": _collect_kb_hashes(knowledge_dir, domain),
            "split_path": str(split_path),
            "acceptance_gate": "v5_paired_location_and_independent_cause_review",
            "trained_files": sorted(trained_files),
        },
        "gate": gate,
        "totals": totals,
        "review_queue": queue,
        "holdout_cases": results,
        "post_fix_negatives": negatives,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agent-agnostic paired A/B/C evaluator (prepare/score or pluggable CLI runner).")
    parser.add_argument("--prepare-tasks", type=Path, default=None,
                        help="Agent-agnostic phase 1: export blind A/B/C tasks JSON (0 LLM calls)")
    parser.add_argument("--gt-out", type=Path, default=None,
                        help="Ground truth JSON output path for --prepare-tasks")
    parser.add_argument("--score-responses", type=Path, default=None,
                        help="Agent-agnostic phase 2: score responses JSON against --gt (0 LLM calls)")
    parser.add_argument("--gt", type=Path, default=None,
                        help="Ground truth JSON path for --score-responses")
    parser.add_argument("--adjudications", type=Path, help="JSON object keyed by review_queue finding hashes")
    parser.add_argument("--rescore", type=Path, default=None, help="Offline rescore an existing eval JSON")
    parser.add_argument("--split", type=Path, default=None)
    parser.add_argument("--repo", type=Path, default=None)
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--max-cases", type=int, default=5)
    parser.add_argument("--max-negatives", type=int, default=3)
    parser.add_argument("--model", default=None)
    parser.add_argument("--runner", default=None, help="Optional pluggable LLM CLI command (or set DTS_KB_LLM_CMD)")
    parser.add_argument("--max-workers", type=int, default=3)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    reviews = common.load_json(args.adjudications) if args.adjudications else None
    if args.score_responses is not None:
        if args.gt is None:
            parser.error("--gt is required with --score-responses")
        rep = score_blind_responses(
            responses_doc=common.load_json(args.score_responses),
            gt_doc=common.load_json(args.gt), reviews=reviews,
        )
        if args.out:
            common.atomic_write_json(args.out, rep)
        print(json.dumps({"gate": rep["gate"], "totals": rep["totals"], "out": str(args.out) if args.out else None}, ensure_ascii=False, indent=2))
        return 0

    if args.prepare_tasks is not None:
        if not args.split or not args.repo:
            parser.error("--split and --repo are required with --prepare-tasks")
        gt_path = args.gt_out or args.prepare_tasks.with_name(args.prepare_tasks.stem + "_gt.json")
        tasks_doc, gt_doc = prepare_blind_eval_tasks(
            split_path=args.split,
            repo=args.repo,
            knowledge_dir=args.knowledge_dir,
            k=args.k,
            max_cases=args.max_cases,
            max_negatives=args.max_negatives,
        )
        common.atomic_write_json(args.prepare_tasks, tasks_doc)
        common.atomic_write_json(gt_path, gt_doc)
        print(json.dumps({
            "tasks_out": str(args.prepare_tasks),
            "gt_out": str(gt_path),
            "domain": tasks_doc["domain"],
            "task_count": tasks_doc["task_count"],
        }, ensure_ascii=False, indent=2))
        return 0

    if args.rescore:
        if not args.repo:
            parser.error("--repo is required with --rescore")
        rep = rescore_existing_report(args.rescore, args.repo, out_path=args.out, reviews=reviews)
        print(json.dumps({"rescored": str(args.rescore), "gate": rep["gate"], "totals": rep["totals"]}, ensure_ascii=False, indent=2))
        return 0

    if not args.split or not args.repo:
        parser.error("--split and --repo are required")

    rep = evaluate_holdout(
        split_path=args.split,
        repo=args.repo,
        knowledge_dir=args.knowledge_dir,
        k=args.k,
        max_cases=args.max_cases,
        max_negatives=args.max_negatives,
        model=args.model,
        runner=args.runner,
        max_workers=args.max_workers,
    )
    if args.out:
        common.atomic_write_json(args.out, rep)
    print(json.dumps({"gate": rep["gate"], "totals": rep["totals"], "out": str(args.out) if args.out else None}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
