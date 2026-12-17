"""Index matching SQL and expected files modified by the same training commit.

A pair is a way to check a historical assertion, never proof of a new feature
combination. No test SQL is executed. Only file references enter the Test Agent.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

import common
import extract
import okf


def parse_history(history: str) -> dict[str, list[dict[str, str]]]:
    pairs = {}
    for block in history.split("@@")[1:]:
        lines = block.splitlines()
        sha, paths = lines[0], set(lines[1:])
        found = []
        for sql in sorted(paths):
            match = re.fullmatch(r"(.*/)?sql/(.+)\.sql", sql)
            if match:
                expected = f"{match[1] or ''}expected/{match[2]}.out"
                if expected in paths:
                    found.append({"sql": sql, "expected": expected})
        pairs[sha] = found
    return pairs


def build_index(repo: Path, knowledge: Path):
    rows = [row for f in sorted((knowledge/"evidence").glob("*.jsonl")) for row in extract.load_evidence(f)]
    revisions = sorted({r["full_commit"] for r in rows})
    if not revisions or any(not re.fullmatch("[a-fA-F0-9]{40}", rev) for rev in revisions):
        raise ValueError("Training evidence must have full Git commit IDs")
    # Read only the named revisions, never the repository history beyond these IDs.
    result = subprocess.run(["git", "-C", str(repo), "log", "--no-walk", "--format=@@%H",
                             "--name-only", "--diff-filter=AM", "--stdin"],
                            input="\n".join(revisions)+"\n", text=True, encoding="utf-8",
                            capture_output=True, check=True)
    pairs = parse_history(result.stdout)
    by_incident = {
        r["id"]: [dict(p, commit=r["full_commit"]) for p in pairs.get(r["full_commit"], [])]
        for r in rows if pairs.get(r["full_commit"])
    }
    coverage = {}
    domains_dir = knowledge / "domains"
    if domains_dir.is_dir():
        for dom_dir in sorted(domains_dir.iterdir()):
            if not dom_dir.is_dir():
                continue
            pack = okf.resolve_pack_path(dom_dir)
            if pack is None:
                continue
            for recipe in okf.load_knowledge_pack(pack).get("test_recipes", []):
                refs = set(recipe["evidence"])
                coverage[recipe["id"]] = {
                    "referenced_incidents": len(refs), "incidents_with_pairs": len(refs & by_incident.keys())
                }
    return {"kind": "co_changed_files_only", "training_commits": len(revisions),
            "commits_with_pairs": sum(bool(p) for p in pairs.values()),
            "pair_count": sum(len(p) for p in pairs.values()),
            "recipes_with_sources": sum(c["incidents_with_pairs"] > 0 for c in coverage.values()),
            "recipe_coverage": coverage, "by_incident": by_incident}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--knowledge-dir", type=Path, default=common.KNOWLEDGE_DIR)
    args = parser.parse_args()
    index = build_index(args.repo, args.knowledge_dir)
    common.atomic_write_json(args.knowledge_dir/"regression_pairs.json", index)
    print(json.dumps({k:v for k,v in index.items() if k != "by_incident"}, indent=2))


if __name__ == "__main__":
    main()
