#!/usr/bin/env python3
"""Unified 3-tier knowledge router for Dev Agents and Test Agents.

Loading formula:
  injected = L1_global (always loaded)
           + L2_domain (loaded only when task hits that responsibility domain)
           + L3_file   (loaded only when task touches that exact file)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import common  # noqa: E402
import okf  # noqa: E402

DIFF_GIT_RE = re.compile(r"^diff --git a/(.+?) b/(.+)$")
DIFF_PLUS_RE = re.compile(r"^\+\+\+ b/(.+)$")


def extract_files_from_diff(diff_text: str) -> list[str]:
    """Extract unique repo-relative file paths touched in a unified git diff."""
    files: list[str] = []
    seen: set[str] = set()
    for line in diff_text.splitlines():
        m = DIFF_GIT_RE.match(line)
        cand = ""
        if m:
            cand = m.group(2).strip()
        else:
            mp = DIFF_PLUS_RE.match(line)
            if mp:
                cand = mp.group(1).strip()
        if not cand or cand == "/dev/null":
            continue
        norm = cand.replace("\\", "/").lstrip("./")
        if norm not in seen:
            seen.add(norm)
            files.append(norm)
    return files


def route_knowledge(
    *,
    mode: str = "dev",
    files: list[str] | None = None,
    domain: str | None = None,
    knowledge_dir: Path | None = None,
    config_dir: Path | None = None,
    include_global: bool = True,
    strict_blind: bool = False,
) -> dict[str, Any]:
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    cfg = common.load_domains_config(config_dir)
    norm_files = list(dict.fromkeys(f.replace("\\", "/").lstrip("./") for f in (files or []) if f.strip()))

    # A supplied domain selects exactly that pack. In automatic mode a
    # multi-file change can touch more than one responsibility domain.
    matched_domains = [domain] if domain else common.matching_domains(norm_files, cfg)
    resolved_domain = matched_domains[0] if matched_domains else "unassigned"

    # L1: Global knowledge (always loaded unless explicitly disabled for A/B)
    l1_items: list[dict[str, Any]] = []
    g_path = okf.resolve_pack_path(kdir / "global")
    if include_global and g_path is not None:
        l1_items = list(okf.load_knowledge_pack(g_path).get("items") or [])

    # L2: Domain knowledge (loaded ONLY for the matched responsibility domain)
    l2_items: list[dict[str, Any]] = []
    l2_recipes: list[dict[str, Any]] = []
    l2_exclusions: list[dict[str, Any]] = []
    for matched in matched_domains:
        d_path = okf.resolve_pack_path(kdir / "domains" / matched)
        if matched not in cfg["domains"] or d_path is None:
            continue
        d_doc = okf.load_knowledge_pack(d_path)
        l2_items.extend(d_doc.get("items") or [])
        l2_recipes.extend(d_doc.get("test_recipes") or [])
        l2_exclusions.extend(d_doc.get("exclusions") or [])

    # L3: File knowledge (loaded ONLY for exact touched files)
    l3_items: list[dict[str, Any]] = []
    matched_l3_files: list[str] = []
    for rel in norm_files:
        slug = common.safe_file_slug(rel)
        f_path = okf.resolve_pack_path(kdir / "files", stem=slug)
        if f_path is not None:
            f_doc = okf.load_knowledge_pack(f_path)
            # Different paths can have the same flattened filename.
            if f_doc.get("file") != rel:
                continue
            l3_items.extend(list(f_doc.get("items") or []))
            matched_l3_files.append(rel)

    # Shape payload cleanly for the consumer
    def _strip_for_dev(it: dict[str, Any]) -> dict[str, Any]:
        out = {
            "id": it["id"],
            "title": it["title"],
            "paths": it.get("paths") or [],
            "symbols": it.get("symbols") or [],
            "invariant": it["invariant"],
            "dev_check": it.get("dev_check", ""),
            "negative_control": it.get("negative_control", ""),
        }
        if it.get("pattern_key"):
            out["pattern_key"] = it["pattern_key"]
        if it.get("trigger_pattern"):
            out["trigger_pattern"] = it["trigger_pattern"]
        if it.get("examples"):
            out["examples"] = it["examples"]
        return out

    if mode == "test":
        active_recipes: list[dict[str, Any]] = []
        if not strict_blind:
            pair_path = kdir / "regression_pairs.json"
            sources = common.load_json(pair_path)["by_incident"] if pair_path.is_file() else {}
            for recipe in l2_recipes:
                rcopy = dict(recipe)
                refs = [pair for eid in rcopy.get("evidence", []) for pair in sources.get(eid, [])]
                if refs:
                    rcopy["regression_sources"] = refs
                active_recipes.append(rcopy)
        payload = {
            "schema_version": 1,
            "mode": "test",
            "strict_blind": strict_blind,
            "resolved_domain": resolved_domain,
            "target_files": norm_files,
            "matched_l3_files": matched_l3_files,
            "L1_global": [_strip_for_dev(x) for x in l1_items],
            "L2_domain_invariants": [_strip_for_dev(x) for x in l2_items],
            "L2_test_recipes": active_recipes,
            "L3_file_invariants": [_strip_for_dev(x) for x in l3_items],
            "exclusions": l2_exclusions,
        }
    else:
        active_recipes = []
        payload = {
            "schema_version": 1,
            "mode": "dev",
            "resolved_domain": resolved_domain,
            "target_files": norm_files,
            "matched_l3_files": matched_l3_files,
            "L1_global": [_strip_for_dev(x) for x in l1_items],
            "L2_domain": [_strip_for_dev(x) for x in l2_items],
            "L3_file": [_strip_for_dev(x) for x in l3_items],
            "exclusions": l2_exclusions,
        }

    total_items = len(l1_items) + len(l2_items) + len(l3_items) + len(active_recipes)
    payload["resolved_domains"] = matched_domains
    payload["quiet_skip"] = total_items == 0 and not l2_exclusions
    payload["counts"] = {
        "L1_global": len(l1_items),
        "L2_domain": len(l2_items),
        "L2_test_recipes": len(active_recipes),
        "L3_file": len(l3_items),
        "exclusions": len(l2_exclusions),
    }
    return payload


def render_prompt_context(routed: dict[str, Any]) -> str:
    """Render a compact, high-signal text block for injecting into Dev/Test Agent prompts."""
    if routed.get("quiet_skip"):
        return ""
    domain_label = ", ".join(routed.get("resolved_domains") or [routed["resolved_domain"]])
    lines: list[str] = [
        f"## GaussDB Repo-Specific Knowledge (domain={domain_label}, mode={routed['mode']})",
        "Only apply items verified against the actual code below; respect negative controls to avoid false positives.",
        "",
    ]

    def _emit_section(header: str, items: list[dict[str, Any]]) -> None:
        if not items:
            return
        lines.append(f"### {header}")
        for it in items:
            lines.append(f"- [{it['id']}] {it['title']}: {it['invariant']}")
            if it.get("trigger_pattern"):
                lines.append(f"  When to apply (generalizable trigger): {it['trigger_pattern']}")
            if it.get("dev_check"):
                lines.append(f"  Check: {it['dev_check']}")
            if it.get("negative_control"):
                lines.append(f"  Valid/Exception: {it['negative_control']}")
            if it.get("examples"):
                lines.append(f"  Historical examples (illustrative only; applies to all similar code): {it['examples']}")
        lines.append("")

    _emit_section("L1 Global Knowledge (Repo-Wide)", routed.get("L1_global") or [])
    _emit_section("L2 Domain Knowledge", routed.get("L2_domain") or routed.get("L2_domain_invariants") or [])
    _emit_section("L3 File Knowledge", routed.get("L3_file") or routed.get("L3_file_invariants") or [])

    if routed.get("L2_test_recipes"):
        lines.append("### L2 Domain Test Recipes (Feature Interactions & Oracles)")
        for tr in routed["L2_test_recipes"]:
            lines.append(
                f"- [{tr.get('id', 'TST')}] {tr.get('feature_combo', '')} | lane={tr.get('runtime_lane', 'sql')} | "
                f"pre={tr.get('preconditions', '')} | input={tr.get('boundary_inputs', '')} | oracle={tr.get('oracle', '')}"
            )
            for ref in tr.get("regression_sources", []):
                lines.append(f"  Historical pair only ({ref['commit'][:10]}): {ref['sql']} -> {ref['expected']}")
        lines.append("")

    if routed.get("exclusions"):
        lines.append("### Known Exclusions (Do NOT flag as bugs)")
        for ex in routed["exclusions"]:
            reason = common.exclusion_reason(ex)
            if reason:
                lines.append(f"- [{ex.get('id', 'EXC')}] {ex.get('title', '')}: {reason}")
        lines.append("")

    return "\n".join(lines).strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Route 3-tier knowledge (L1 global + L2 domain + L3 file).")
    parser.add_argument("--mode", choices=["dev", "test"], default="dev")
    parser.add_argument("--domain", default="")
    parser.add_argument("--file", action="append", default=[])
    parser.add_argument("--diff", default="", help="Path to unified git diff file, or '-' to read diff from stdin")
    parser.add_argument("--commit", default="")
    parser.add_argument("--repo", type=Path, default=None)
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--no-global", action="store_true", default=False)
    parser.add_argument("--blind", action="store_true", default=False,
                        help="Strict blind mode (mode=test): omit test_recipes and regression_sources")
    parser.add_argument("--format", choices=["json", "prompt"], default="json")
    args = parser.parse_args(argv)

    files = list(args.file)
    if args.diff:
        diff_text = sys.stdin.read() if args.diff == "-" else Path(args.diff).read_text(encoding="utf-8", errors="replace")
        files.extend(extract_files_from_diff(diff_text))
    if args.commit and args.repo:
        out = common.run_git(args.repo, ["diff-tree", "--no-commit-id", "--name-only", "-r", args.commit])
        files.extend(ln.strip() for ln in out.splitlines() if ln.strip())

    routed = route_knowledge(
        mode=args.mode,
        files=files,
        domain=args.domain or None,
        knowledge_dir=args.knowledge_dir,
        include_global=not args.no_global,
        strict_blind=args.blind,
    )
    if args.format == "prompt":
        print(render_prompt_context(routed))
    else:
        print(json.dumps(routed, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
