#!/usr/bin/env python3
"""Verify 3-tier knowledge packs (L1 global / L2 domain / L3 file) against a target repo."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import incidents  # noqa: E402
import signals  # noqa: E402
import okf  # noqa: E402

WITNESS_RE = re.compile(r"^([^\s:]+):(\d+)(?:\s+(.+))?$")


def check_witness(repo: Path, witness: str) -> str | None:
    text = witness.strip().strip("`")
    m = WITNESS_RE.match(text)
    if not m:
        return f"malformed_witness:{witness}"
    rel, line_no, snippet = m.group(1).replace("\\", "/"), int(m.group(2)), (m.group(3) or "").strip()
    fpath = repo / rel
    if not fpath.resolve().is_relative_to(repo.resolve()):
        return f"witness_outside_repo:{rel}"
    if not fpath.is_file():
        return f"witness_missing_file:{rel}"
    lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
    if line_no < 1 or line_no > len(lines):
        return f"witness_line_oob:{rel}:{line_no} (max {len(lines)})"
    if snippet:
        lo = max(0, line_no - 6)
        hi = min(len(lines), line_no + 5)
        window = "\n".join(lines[lo:hi])
        if snippet not in window:
            return f"witness_snippet_not_found:{rel}:{line_no}"
    return None


def verify_knowledge(
    *,
    repo: Path,
    knowledge_dir: Path | None = None,
    config_dir: Path | None = None,
    require_witness: bool = False,
    min_evidence: int = 1,
) -> dict[str, Any]:
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    cfg = common.load_domains_config(config_dir)
    forbidden_sole = set(cfg.get("forbidden_sole_paths") or [])
    stoplist = common.load_symbol_stoplist(config_dir)

    failures: list[str] = []
    advisories: list[str] = []
    counts = {"L1_global": 0, "L2_domain": 0, "L3_file": 0}
    sources = incidents.records(kdir)
    identity = incidents.identities(sources)
    source_domains = {r["id"]: r["domain"] for r in sources}
    pattern_cfg = signals.load_patterns_config(config_dir) if any(r.get("status") for r in sources) else {}
    invalid_sources = {r["id"] for r in sources if signals.excluded_status(r, pattern_cfg)}
    evidence_by_domain = {}
    for r in sources:
        evidence_by_domain.setdefault(r["domain"], set()).add(r["id"])
    published_ids: set[str] = set()

    def _check_evidence(entries, label, allowed):
        for item in entries:
            item_id = item.get("id")
            if item_id and item_id in published_ids:
                failures.append(f"{label}: duplicate knowledge id {item_id}")
            if item_id:
                published_ids.add(item_id)
            refs = item.get("evidence")
            if not isinstance(refs, list) or not refs or not all(isinstance(r, str) for r in refs):
                failures.append(f"{label}:{item_id}: missing or malformed evidence")
                continue
            invalid = sorted(set(refs) & invalid_sources)
            if invalid:
                failures.append(f"{label}:{item_id}: excluded ticket status for {invalid}")
            count = len(incidents.independent(set(refs) - invalid_sources, identity))
            if count < min_evidence:
                failures.append(f"{label}:{item_id}: overfit risk — {count} independent incidents < {min_evidence}")
            if label == "global" and min_evidence >= 2:
                cited_domains = {source_domains.get(e) for e in refs}
                if len(cited_domains) < 2:
                    failures.append(f"{label}:{item_id}: global evidence must span at least two domains")
            missing = sorted(set(refs) - allowed)
            if missing:
                failures.append(f"{label}:{item_id}: unresolved evidence {missing}")

    def _validate_entries(tier: str, entries: list[dict[str, Any]], source_label: str) -> None:
        for e in entries:
            eid = str(e.get("id") or "MISSING_ID")
            if not e.get("id") or not e.get("title") or not e.get("invariant"):
                failures.append(f"{source_label}:{eid}: missing required fields (id/title/invariant)")
                continue
            paths = [p.replace("\\", "/").lstrip("./") for p in (e.get("paths") or [])]
            symbols = [str(s).strip() for s in (e.get("symbols") or []) if str(s).strip()]

            if paths and len(paths) == 1 and paths[0] in forbidden_sole:
                failures.append(f"{source_label}:{eid}: forbidden sole registry path {paths[0]}")

            for p in paths:
                if "*" not in p and not (repo / p).exists():
                    failures.append(f"{source_label}:{eid}: bound path missing in repo: {p}")

            if tier == "L1_global":
                non_stop = [s for s in symbols if not (common.normalize_symbol(s) <= stoplist)]
                if not non_stop and not paths:
                    advisories.append(f"{source_label}:{eid}: L1 entry has no specific symbols or paths")

            if not e.get("negative_control"):
                advisories.append(f"{source_label}:{eid}: missing negative_control")

            witness = str(e.get("witness") or "").strip()
            if witness:
                err = check_witness(repo, witness)
                if err:
                    failures.append(f"{source_label}:{eid}: {err}")
            elif require_witness:
                failures.append(f"{source_label}:{eid}: missing witness (--require-witness)")
            else:
                advisories.append(f"{source_label}:{eid}: missing witness")

            counts[tier] += 1

    # L1 global
    global_path = okf.resolve_pack_path(kdir / "global")
    if global_path is not None:
        doc = okf.load_knowledge_pack(global_path)
        _check_evidence(doc.get("items", []), "global", set().union(*evidence_by_domain.values()) if evidence_by_domain else set())
        _validate_entries("L1_global", list(doc.get("items") or []), f"global/{global_path.name}")

    # L2 domains
    domains_dir = kdir / "domains"
    if domains_dir.is_dir():
        for d in sorted(domains_dir.iterdir()):
            if not d.is_dir():
                continue
            kp = okf.resolve_pack_path(d)
            if kp is not None:
                doc = okf.load_knowledge_pack(kp)
                allowed = evidence_by_domain.get(d.name, set())
                if "evidence_ids" in doc:
                    declared = set(doc["evidence_ids"])
                    if declared - allowed:
                        failures.append(f"domains/{d.name}: unknown training ids {sorted(declared - allowed)}")
                    allowed = allowed & declared
                for section in ("items", "exclusions", "test_recipes"):
                    _check_evidence(doc.get(section, []), f"domains/{d.name}/{section}", allowed)
                _validate_entries("L2_domain", list(doc.get("items") or []), f"domains/{d.name}/{kp.name}")
                for ex in doc.get("exclusions") or []:
                    if not common.exclusion_reason(ex):
                        failures.append(f"domains/{d.name}:{ex.get('id')}: missing exclusion rationale")
                for recipe in doc.get("test_recipes") or []:
                    for field in ("id", "feature_combo", "runtime_lane", "preconditions", "boundary_inputs", "oracle", "evidence"):
                        if not recipe.get(field):
                            failures.append(f"domains/{d.name}:{recipe.get('id')}: missing recipe {field}")

    # L3 files
    files_dir = kdir / "files"
    if files_dir.is_dir():
        for fp in okf.iter_l3_pack_paths(files_dir):
            doc = okf.load_knowledge_pack(fp)
            default_dom = str(doc.get("domain") or "")
            for item in doc.get("items", []):
                item_dom = str(item.get("source_domain") or default_dom)
                _check_evidence([item], f"files/{fp.name}", evidence_by_domain.get(item_dom, set()))
            target_file = str(doc.get("file") or "").replace("\\", "/").lstrip("./")
            if target_file and not (repo / target_file).is_file():
                failures.append(f"files/{fp.name}: target file missing in repo: {target_file}")
            _validate_entries("L3_file", list(doc.get("items") or []), f"files/{fp.name}")

    return {
        "status": "PASS" if not failures else "FAIL",
        "counts": counts,
        "failure_count": len(failures),
        "advisory_count": len(advisories),
        "failures": failures,
        "advisories": advisories,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify 3-tier knowledge integrity against repo.")
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--require-witness", action="store_true", default=False)
    parser.add_argument("--min-evidence", type=int, default=1,
                        help="Anti-overfitting gate: minimum distinct evidence IDs per rule (use 2 for v2 packs)")
    parser.add_argument("--strict", action="store_true", default=False,
                        help="Fail if any advisories are present in addition to failures")
    args = parser.parse_args(argv)

    rep = verify_knowledge(
        repo=args.repo,
        knowledge_dir=args.knowledge_dir,
        require_witness=args.require_witness,
        min_evidence=args.min_evidence,
    )
    if args.strict and rep["advisory_count"] > 0:
        rep["status"] = "FAIL"
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
