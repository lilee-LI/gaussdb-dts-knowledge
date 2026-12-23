#!/usr/bin/env python3
"""Automatic Cleaning & Hygiene Gate (宁缺毋滥).

Provides TWO mandatory quality gates:
1. Pre-synthesis Evidence Triage (`clean_evidence_records`):
   Automatically rejects commits/DTS that cannot provide reusable engineering knowledge:
   - Typos, code style, codecheck, lint, formatting, comment/log-only edits
   - Trivial coding mistakes (isolated 1-line missing `return`, bare NULL check,
     simple off-by-one/variable typo with no GaussDB-specific architectural signal)
   - Records with zero repo-specific architectural signals
2. Post-synthesis Knowledge Base Auto-Cleaning (`clean_knowledge_base`):
   Audits and optionally prunes (`--apply`) existing OKF `.md` packs to remove:
   - Single-commit overfit items (`len(evidence) < min_evidence`)
   - Stale items whose source `witness` no longer matches repo HEAD
   - Generic C++/SQL platitudes that lack any concrete repo-specific symbols or paths
   - Empty L3 files left after pruning (rebuilds OKF `index.md` automatically)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cluster  # noqa: E402
import common  # noqa: E402
import extract  # noqa: E402
import okf  # noqa: E402
import verify  # noqa: E402

TRIVIAL_CODING_MISTAKE_SUBJECT_RE = re.compile(
    r"("
    r"missing\s+return|add\s+missing\s+return|null\s+pointer|nullptr|check\s+null|"
    r"uninitialized\s+variable|unused\s+variable|wrong\s+variable|variable\s+name|"
    r"off[\s-]by[\s-]one|array\s+index|buffer\s+size\s+typo|log\s+style|print\s+info|"
    r"计数变量错误|变量名错误|拼写错误|笔误|漏写\s*return|缺少\s*return|打印信息错误|日志格式|代码风格|空指针判空"
    r")",
    re.IGNORECASE,
)

LOG_OR_COMMENT_ONLY_LINE_RE = re.compile(
    r"^\s*(//|/\*|\*|ereport\s*\(\s*(LOG|DEBUG\d|INFO)|elog\s*\(\s*(LOG|DEBUG\d|INFO)|printf\s*\(|fprintf\s*\()"
)

TRIVIAL_NULL_OR_RETURN_LINE_RE = re.compile(
    r"^\s*(if\s*\(\s*!?\s*[A-Za-z_][A-Za-z0-9_.\->]*\s*(==\s*NULL|!=\s*NULL|==\s*nullptr|!=\s*nullptr)?\s*\)|return\b|break;|continue;|\{|\})\s*$"
)


def _diff_delta_lines(diff_excerpt: str) -> list[str]:
    out: list[str] = []
    for ln in (diff_excerpt or "").splitlines():
        if ln.startswith(("+++", "---")):
            continue
        if ln.startswith(("+", "-")):
            body = ln[1:].strip()
            if body:
                out.append(body)
    return out


def assess_evidence_learnability(
    record: dict[str, Any],
    patterns_cfg: dict[str, Any],
) -> dict[str, Any]:
    """Decide whether a single DTS/commit record is worth learning from (宁缺毋滥)."""
    title = str(record.get("title") or "")
    delta = _diff_delta_lines(str(record.get("diff_excerpt") or ""))

    # 1. Explicit non-reusable subject (typo, code style, codecheck, testcase-only)
    cls = cluster.classify_incident(record, patterns_cfg)
    if not cls["reusable"] and cls["reason"].startswith("non_reusable_subject:"):
        return {
            "learnable": False,
            "reason": cls["reason"],
            "pattern_key": None,
            "matched_signals": [],
        }

    # 2. Log-only or comment-only diff (no real logic change)
    if delta and all(LOG_OR_COMMENT_ONLY_LINE_RE.match(ln) for ln in delta):
        return {
            "learnable": False,
            "reason": "log_or_comment_only_diff",
            "pattern_key": None,
            "matched_signals": [],
        }

    # 3. Trivial coding mistake (missing return / bare NULL check / variable name typo)
    #    Allow through ONLY if it also carries >= 2 strong repo-specific architectural signals.
    sig_count = len(cls.get("matched_signals") or [])
    if TRIVIAL_CODING_MISTAKE_SUBJECT_RE.search(title) and sig_count < 2:
        return {
            "learnable": False,
            "reason": "trivial_coding_mistake_subject",
            "pattern_key": None,
            "matched_signals": cls.get("matched_signals") or [],
        }

    if 0 < len(delta) <= 4 and all(TRIVIAL_NULL_OR_RETURN_LINE_RE.match(ln) for ln in delta) and sig_count < 2:
        return {
            "learnable": False,
            "reason": "trivial_null_or_return_guard_only",
            "pattern_key": None,
            "matched_signals": cls.get("matched_signals") or [],
        }

    # 4. Must carry at least 1 GaussDB/openGauss architectural signal (or explicit engineer RCA in a real DTS ticket)
    if not cls["reusable"]:
        if record.get("source_quality") == "ticket_enriched" and str(record.get("dev_rca") or "").strip():
            return {
                "learnable": True,
                "reason": "",
                "pattern_key": "ticket_rca_signal",
                "matched_signals": ["dev_rca"],
            }
        return {
            "learnable": False,
            "reason": cls["reason"] or "no_reusable_architectural_signal",
            "pattern_key": None,
            "matched_signals": [],
        }

    return {
        "learnable": True,
        "reason": "",
        "pattern_key": cls["pattern_key"],
        "matched_signals": cls["matched_signals"],
    }


def filter_evidence_records(
    records: list[dict[str, Any]],
    *,
    config_dir: Path | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split evidence records into (learnable_records, rejected_records)."""
    cfg = cluster.load_patterns_config(config_dir)
    kept: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for rec in records:
        verdict = assess_evidence_learnability(rec, cfg)
        if verdict["learnable"]:
            kept.append(rec)
        else:
            rejected.append({
                "id": rec.get("id", ""),
                "domain": rec.get("domain", ""),
                "commit": (rec.get("commits") or [""])[0],
                "title": rec.get("title", ""),
                "reason": verdict["reason"],
            })
    return kept, rejected


def clean_knowledge_base(
    *,
    repo: Path,
    knowledge_dir: Path | None = None,
    config_dir: Path | None = None,
    min_evidence: int = 2,
    apply: bool = False,
) -> dict[str, Any]:
    """Audit and optionally auto-prune low-value / overfit / stale items across L1/L2/L3 OKF packs."""
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    stoplist = common.load_symbol_stoplist(config_dir)

    # Part A: Evidence learnability audit
    ev_summary: dict[str, Any] = {}
    all_rejected_ev: list[dict[str, Any]] = []
    ev_dir = kdir / "evidence"
    if ev_dir.is_dir():
        for ep in sorted(ev_dir.glob("*.jsonl")):
            rows = extract.load_evidence(ep)
            kept, rej = filter_evidence_records(rows, config_dir=config_dir)
            ev_summary[ep.stem] = {
                "total": len(rows),
                "learnable": len(kept),
                "rejected": len(rej),
            }
            all_rejected_ev.extend(rej)

    # Part B: Knowledge pack hygiene audit & optional pruning
    pruned_items: list[dict[str, Any]] = []
    removed_files: list[str] = []

    def _item_prune_reason(it: dict[str, Any]) -> str | None:
        ev_refs = list(dict.fromkeys(it.get("evidence") or []))
        if len(ev_refs) < min_evidence:
            return f"overfit_low_evidence:{len(ev_refs)}<{min_evidence}"
        witness = str(it.get("witness") or "").strip()
        if witness:
            werr = verify.check_witness(repo, witness)
            if werr:
                return f"stale_witness:{werr}"
        paths = [p for p in (it.get("paths") or []) if p]
        symbols = [s for s in (it.get("symbols") or []) if s]
        non_stop = [s for s in symbols if not (common.normalize_symbol(s) <= stoplist)]
        if not non_stop and not paths:
            return "generic_no_repo_anchor"
        return None

    def _process_pack(path: Path, *, delete_if_empty: bool = False) -> None:
        doc = okf.load_knowledge_pack(path)
        old_items = list(doc.get("items") or [])
        kept_items: list[dict[str, Any]] = []
        changed = False
        for it in old_items:
            reason = _item_prune_reason(it)
            if reason:
                changed = True
                pruned_items.append({
                    "pack": str(path.relative_to(kdir)).replace("\\", "/"),
                    "id": it.get("id", ""),
                    "title": it.get("title", ""),
                    "reason": reason,
                })
            else:
                kept_items.append(it)
        if changed and apply:
            if delete_if_empty and not kept_items:
                path.unlink(missing_ok=True)
                removed_files.append(str(path.relative_to(kdir)).replace("\\", "/"))
            else:
                doc["items"] = kept_items
                doc["content_sha256"] = common.sha256_text(
                    json.dumps(kept_items, sort_keys=True, ensure_ascii=False)
                )
                okf.write_okf_pack(path, doc)

    gp = okf.resolve_pack_path(kdir / "global")
    if gp is not None and gp.suffix == ".md":
        _process_pack(gp, delete_if_empty=False)

    ddir = kdir / "domains"
    if ddir.is_dir():
        for sub in sorted(ddir.iterdir()):
            if not sub.is_dir():
                continue
            dp = okf.resolve_pack_path(sub)
            if dp is not None and dp.suffix == ".md":
                _process_pack(dp, delete_if_empty=False)

    fdir = kdir / "files"
    if fdir.is_dir():
        for fp in okf.iter_l3_pack_paths(fdir):
            if fp.suffix == ".md":
                _process_pack(fp, delete_if_empty=True)

    if apply and (pruned_items or removed_files):
        okf.rebuild_okf_indexes(kdir)

    return {
        "schema_version": 2,
        "mode": "apply" if apply else "dry_run",
        "min_evidence": min_evidence,
        "evidence_triage": {
            "by_domain": ev_summary,
            "total_rejected": len(all_rejected_ev),
            "rejected_sample": all_rejected_ev[:30],
        },
        "kb_pruning": {
            "pruned_count": len(pruned_items),
            "removed_l3_files": removed_files,
            "pruned_items": pruned_items,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Automatic cleaning & hygiene gate: reject trivial/typo DTS and prune overfit/stale KB rules."
    )
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--config-dir", type=Path, default=None)
    parser.add_argument("--min-evidence", type=int, default=2,
                        help="Minimum distinct evidence IDs required to keep a rule (default: 2)")
    parser.add_argument("--apply", action="store_true", default=False,
                        help="Actually prune offending items from OKF .md packs (default: dry-run)")
    parser.add_argument("--out", type=Path, default=None,
                        help="Optional path to write cleaning report JSON")
    args = parser.parse_args(argv)

    rep = clean_knowledge_base(
        repo=args.repo,
        knowledge_dir=args.knowledge_dir,
        config_dir=args.config_dir,
        min_evidence=args.min_evidence,
        apply=args.apply,
    )
    if args.out:
        common.atomic_write_json(args.out, rep)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
