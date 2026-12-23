#!/usr/bin/env python3
"""Independent Skeptic / Fact-Check Gate for OKF Knowledge Packs.

Guarantees semantic accuracy beyond deterministic syntax/witness checks by bundling
each rule with its cited historical diffs AND the current repo HEAD source window
around its witness, so an independent Skeptic Agent (or pluggable CLI runner) can
falsify exaggerations, polarity flips, or unsupported claims before publication.

Agent-Agnostic Two-Phase Flow:
1. Export verification prompt (0 LLM calls):
   python pipeline/factcheck.py --pack knowledge/domains/tablecmds_ddl/knowledge.md \
     --repo D:/lxm/code/openGauss-server --export-prompt /tmp/fc_prompt.txt
2. Independent Skeptic Agent audits each rule against diffs + HEAD code and writes
   verdicts JSON (`{"verdicts": [{"id": "...", "verdict": "PASS|REVISE|REJECT", ...}]}`).
3. Apply verdicts deterministically (0 LLM calls):
   python pipeline/factcheck.py --pack knowledge/domains/tablecmds_ddl/knowledge.md \
     --apply-verdicts /tmp/fc_verdicts.json [--prune-rejected]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import extract  # noqa: E402
import okf  # noqa: E402
import verify  # noqa: E402


SKEPTIC_PROMPT_TEMPLATE = """You are an independent, strictly skeptical GaussDB/openGauss kernel code auditor.
Your ONLY job is to FACT-CHECK and FALSIFY the distilled knowledge rules below against their cited
historical diffs and current repo HEAD source snippets. Do NOT be polite; reject or flag any inaccuracy!

AUDIT EACH RULE ON 4 STRICT DIMENSIONS:
1. **Evidence Fidelity**: Is every concrete claim in `invariant` and `examples` actually supported by the cited diffs? Flag any hallucinated function, field, or mechanism.
2. **Polarity & Condition Accuracy**: Are all boolean conditions, lock orders, return values, and state transitions 100% accurate (zero inverted polarity or swapped macros)?
3. **Scope Precision**: Did the rule over-generalize a narrow condition (e.g., `SS_IN_REFORM`-only or `B_FORMAT`-only) into an unconditional universal claim without stating the boundary in `negative_control`?
4. **HEAD Code Consistency**: Do the referenced symbols and contracts still hold in the current HEAD source snippet?

VERDICT DEFINITIONS:
- `PASS`: 100% factually accurate, properly scoped, zero polarity errors, supported by diffs + HEAD code.
- `REVISE`: Core insight is real, but wording over-generalizes, misses a condition, or has a minor inaccuracy (provide exact `suggested_fix`).
- `REJECT`: Hallucinated, inverted polarity, contradicts diffs/HEAD code, or is a non-reusable patch diary.

Return ONLY a single valid JSON object:
{{
  "verdicts": [
    {{
      "id": "<RULE_ID>",
      "verdict": "PASS|REVISE|REJECT",
      "issues": ["concise factual issue if not PASS"],
      "suggested_fix": "concrete correction if REVISE, else empty string"
    }}
  ]
}}

=== RULES TO FACT-CHECK ({pack_label}) ===
{rules_block}
"""


def _read_head_window(repo: Path, witness: str, radius: int = 20) -> str:
    m = verify.WITNESS_RE.match((witness or "").strip().strip("`"))
    if not m:
        return "(no witness anchored)"
    rel = m.group(1).replace("\\", "/").lstrip("./")
    line_no = int(m.group(2))
    fpath = repo / rel
    if not fpath.is_file():
        return f"(missing file in repo: {rel})"
    lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
    lo = max(1, line_no - radius)
    hi = min(len(lines), line_no + radius)
    excerpt = [f"{ln}: {lines[ln - 1]}" for ln in range(lo, hi + 1)]
    return f"File: {rel} (lines {lo}-{hi})\n```cpp\n" + "\n".join(excerpt) + "\n```"


def _load_all_evidence_index(knowledge_dir: Path) -> dict[str, dict[str, Any]]:
    idx: dict[str, dict[str, Any]] = {}
    ev_dir = knowledge_dir / "evidence"
    if ev_dir.is_dir():
        for p in sorted(ev_dir.glob("*.jsonl")):
            for row in extract.load_evidence(p):
                idx[str(row["id"])] = row
    return idx


def build_factcheck_bundle(
    *,
    pack_path: Path,
    repo: Path,
    knowledge_dir: Path | None = None,
    max_diffs_per_rule: int = 4,
    max_diff_lines: int = 45,
) -> dict[str, Any]:
    """Build a self-contained Skeptic fact-check prompt with real diffs + HEAD source windows."""
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    doc = okf.load_knowledge_pack(pack_path)
    items = [it for section in ("items", "test_recipes", "exclusions") for it in doc.get(section, [])]
    ev_index = _load_all_evidence_index(kdir)

    blocks: list[str] = []
    rule_ids: list[str] = []
    for it in items:
        rid = str(it.get("id") or "")
        rule_ids.append(rid)
        ev_chunks: list[str] = []
        for eid in list(it.get("evidence") or [])[:max_diffs_per_rule]:
            rec = ev_index.get(eid)
            if not rec:
                ev_chunks.append(f"  - [{eid}] (MISSING IN EVIDENCE STORE!)")
                continue
            diff_lines = str(rec.get("diff_excerpt") or "").splitlines()
            if len(diff_lines) > max_diff_lines:
                diff_snippet = "\n".join(diff_lines[:max_diff_lines]) + f"\n... [truncated {len(diff_lines) - max_diff_lines} lines]"
            else:
                diff_snippet = "\n".join(diff_lines)
            ev_chunks.append(
                f"  - [{eid}] ({rec.get('commit_date', '')}) {rec.get('title', '')}\n"
                f"    Files: {', '.join(rec.get('files') or [])}\n"
                f"    Diff:\n{diff_snippet}"
            )

        head_ctx = _read_head_window(repo, str(it.get("witness") or ""))
        blocks.append(
            f"### RULE [{rid}] {it.get('title', '')}\n"
            f"- recipe_or_exclusion: {json.dumps({k: it[k] for k in ('feature_combo','preconditions','runtime_lane','boundary_inputs','oracle','rationale') if k in it}, ensure_ascii=False)}\n"
            f"- category: {it.get('category', '')}\n"
            f"- pattern_key: {it.get('pattern_key', '')}\n"
            f"- paths: {', '.join(it.get('paths') or [])}\n"
            f"- symbols: {', '.join(it.get('symbols') or [])}\n"
            f"- trigger_pattern: {it.get('trigger_pattern', '')}\n"
            f"- invariant: {it.get('invariant', '')}\n"
            f"- dev_check: {it.get('dev_check', '')}\n"
            f"- negative_control: {it.get('negative_control', '')}\n"
            f"- examples: {it.get('examples', '')}\n"
            f"- witness: {it.get('witness', '')}\n"
            f"#### Cited Historical Diffs ({len(it.get('evidence') or [])} total, showing up to {max_diffs_per_rule}):\n"
            + ("\n".join(ev_chunks) if ev_chunks else "  (none)")
            + f"\n#### Current Repo HEAD Source Around Witness:\n{head_ctx}\n"
        )

    pack_label = str(pack_path.name)
    prompt = SKEPTIC_PROMPT_TEMPLATE.format(
        pack_label=pack_label,
        rules_block="\n\n".join(blocks),
    )
    return {
        "pack_path": str(pack_path),
        "rule_count": len(items),
        "rule_ids": rule_ids,
        "prompt": prompt,
    }


def apply_factcheck_verdicts(
    *,
    pack_path: Path,
    verdicts_doc: dict[str, Any],
    knowledge_dir: Path | None = None,
    prune_rejected: bool = False,
) -> dict[str, Any]:
    """Evaluate Skeptic verdicts against a pack and optionally prune REJECTed rules."""
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    doc = okf.load_knowledge_pack(pack_path)
    items = [it for section in ("items", "test_recipes", "exclusions") for it in doc.get(section, [])]
    by_id: dict[str, dict[str, Any]] = {}
    for v in verdicts_doc.get("verdicts") or []:
        if isinstance(v, dict) and v.get("id"):
            by_id[str(v["id"])] = v

    passed: list[str] = []
    revise: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    missing: list[str] = []

    for it in items:
        rid = str(it.get("id") or "")
        v = by_id.get(rid)
        if not v:
            missing.append(rid)
            continue
        status = str(v.get("verdict") or "").strip().upper()
        if status == "PASS":
            passed.append(rid)
        elif status == "REVISE":
            revise.append({"id": rid, "issues": v.get("issues") or [], "suggested_fix": v.get("suggested_fix") or ""})
        else:
            rejected.append({"id": rid, "issues": v.get("issues") or []})

    pruned_ids: list[str] = []
    if prune_rejected and rejected:
        rej_set = {r["id"] for r in rejected}
        kept = [it for it in items if str(it.get("id") or "") not in rej_set]
        pruned_ids = sorted(rej_set)
        for section in ("items", "test_recipes", "exclusions"):
            if section in doc:
                doc[section] = [it for it in doc[section] if it["id"] not in rej_set]
        doc["content_sha256"] = common.sha256_text(json.dumps(kept, sort_keys=True, ensure_ascii=False))
        okf.write_okf_pack(pack_path, doc)
        okf.rebuild_okf_indexes(kdir)

    all_clean = not revise and not rejected and not missing
    return {
        "pack_path": str(pack_path),
        "status": "PASS" if all_clean else "FAIL",
        "counts": {
            "total": len(items),
            "passed": len(passed),
            "revise": len(revise),
            "rejected": len(rejected),
            "missing": len(missing),
        },
        "passed": passed,
        "revise": revise,
        "rejected": rejected,
        "missing": missing,
        "pruned_ids": pruned_ids,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Independent Skeptic Fact-Check gate for OKF knowledge packs.")
    parser.add_argument("--pack", required=True, type=Path, help="Path to OKF knowledge .md pack")
    parser.add_argument("--repo", type=Path, default=None, help="Target repo path (required for --export-prompt or --run)")
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--export-prompt", type=Path, default=None,
                        help="Agent-agnostic phase 1: export Skeptic audit prompt (0 LLM calls)")
    parser.add_argument("--apply-verdicts", type=Path, default=None,
                        help="Agent-agnostic phase 2: apply Skeptic verdicts JSON (0 LLM calls)")
    parser.add_argument("--run", action="store_true", default=False,
                        help="Unattended CLI mode: run Skeptic via pluggable --runner / DTS_KB_LLM_CMD")
    parser.add_argument("--runner", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--prune-rejected", action="store_true", default=False,
                        help="Remove REJECTed rules from the OKF pack automatically")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.export_prompt is not None:
        if args.repo is None:
            parser.error("--repo is required with --export-prompt")
        bundle = build_factcheck_bundle(pack_path=args.pack, repo=args.repo, knowledge_dir=args.knowledge_dir)
        common.atomic_write_text(args.export_prompt, bundle["prompt"])
        print(json.dumps({
            "exported_prompt": str(args.export_prompt),
            "pack_path": bundle["pack_path"],
            "rule_count": bundle["rule_count"],
            "rule_ids": bundle["rule_ids"],
        }, ensure_ascii=False, indent=2))
        return 0

    if args.apply_verdicts is not None:
        rep = apply_factcheck_verdicts(
            pack_path=args.pack,
            verdicts_doc=common.load_json(args.apply_verdicts),
            knowledge_dir=args.knowledge_dir,
            prune_rejected=args.prune_rejected,
        )
        if args.out:
            common.atomic_write_json(args.out, rep)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if rep["status"] == "PASS" else 1

    if args.run:
        if args.repo is None:
            parser.error("--repo is required with --run")
        bundle = build_factcheck_bundle(pack_path=args.pack, repo=args.repo, knowledge_dir=args.knowledge_dir)
        env = common.invoke_llm(bundle["prompt"], runner=args.runner, model=args.model, timeout_sec=240, max_turns=1)
        verdicts_doc = common.extract_json_object(env["result"])
        rep = apply_factcheck_verdicts(
            pack_path=args.pack,
            verdicts_doc=verdicts_doc,
            knowledge_dir=args.knowledge_dir,
            prune_rejected=args.prune_rejected,
        )
        if args.out:
            common.atomic_write_json(args.out, rep)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if rep["status"] == "PASS" else 1

    parser.error("Specify one of --export-prompt, --apply-verdicts, or --run")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
