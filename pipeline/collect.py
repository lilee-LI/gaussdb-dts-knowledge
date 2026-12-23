#!/usr/bin/env python3
"""Stage 1: Collect bugfix commits / DTS records and build leak-free time splits."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

NOISE_SUBJECT_RE = re.compile(
    r"\b(typo|spelling|comment|format|lint|revert|merge|copyright|codecheck|code\s*style|codestyle|compile\s+warning|clean\s+warning|repair\s+testcase|fix\s+testcase)\b",
    re.IGNORECASE,
)


def is_kernel_source(rel_path: str) -> bool:
    p = rel_path.replace("\\", "/").lstrip("./")
    return p.endswith((".cpp", ".c", ".h", ".hpp")) and (
        p.startswith("src/gausskernel/") or p.startswith("src/common/backend/")
    )


def order_domain_files(files: list[str], domain: str, cfg: dict[str, Any]) -> list[str]:
    """Preserve cross-file context while making the primary test target in-domain."""
    matches = [f for f in files if domain in common.matching_domains([f], cfg)]
    return matches + [f for f in files if f not in matches] if matches else []


def load_exclude_commits(paths: list[Path] | None) -> set[str]:
    """Load short/full commit SHAs to exclude (supports .txt, .json, .jsonl)."""
    excluded: set[str] = set()
    for p in paths or []:
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for m in re.findall(r"\b[0-9a-f]{7,40}\b", text, re.IGNORECASE):
            excluded.add(m.lower()[:10])
    return excluded


def collect_domain_split(
    *,
    repo: Path,
    domain: str,
    cutoff_date: str = "2026-01-01",
    max_train: int = 25,
    max_holdout: int = 10,
    max_files_per_commit: int = 8,
    max_diff_lines: int = 260,
    scan_limit: int = 800,
    config_dir: Path | None = None,
    exclude_commit_files: list[Path] | None = None,
    use_default_exclude: bool = True,
) -> dict[str, Any]:
    domains_cfg = common.load_domains_config(config_dir)
    spec = (domains_cfg.get("domains") or {}).get(domain)
    if not spec:
        raise ValueError(f"Unknown domain: {domain}")
    prefixes = list(spec.get("path_prefixes") or [])
    if not prefixes:
        raise ValueError(f"Domain {domain} has no path_prefixes")

    ex_files: list[Path] = []
    if use_default_exclude:
        default_bl = (config_dir or common.CONFIG_DIR) / "excluded_commits.txt"
        if default_bl.is_file():
            ex_files.append(default_bl)
    ex_files.extend(exclude_commit_files or [])
    excluded_shas = load_exclude_commits(ex_files)

    log_out = common.run_git(
        repo,
        [
            "log",
            "--no-merges",
            f"-n{scan_limit}",
            "--extended-regexp",
            "--grep=fix|bugfix|修复|repair|解决",
            "-i",
            "--format=%H\t%cs\t%s",
            "--",
            *prefixes,
        ],
    )

    train: list[dict[str, Any]] = []
    holdout: list[dict[str, Any]] = []
    filtered: list[dict[str, str]] = []
    seen_patch_hashes: set[str] = set()
    excluded_hits = 0

    for line in log_out.splitlines():
        if "\t" not in line:
            continue
        parts = line.split("\t", 2)
        if len(parts) != 3:
            continue
        sha, cdate, subject = parts[0].strip(), parts[1].strip(), parts[2].strip()
        short_lower = sha[:10].lower()
        if short_lower in excluded_shas:
            excluded_hits += 1
            filtered.append({"commit": sha[:10], "reason": "excluded_known_commit", "subject": subject})
            continue
        if NOISE_SUBJECT_RE.search(subject):
            filtered.append({"commit": sha[:10], "reason": "noise_subject", "subject": subject})
            continue

        files_raw = common.run_git(
            repo, ["diff-tree", "--no-commit-id", "--name-only", "-r", sha]
        ).splitlines()
        kfiles = sorted(f.strip().replace("\\", "/") for f in files_raw if is_kernel_source(f.strip()))
        kfiles = order_domain_files(kfiles, domain, domains_cfg)
        if not kfiles:
            filtered.append({"commit": sha[:10], "reason": "no_domain_kernel_files", "subject": subject})
            continue
        if len(kfiles) > max_files_per_commit:
            filtered.append({"commit": sha[:10], "reason": "too_many_files", "subject": subject})
            continue

        stat_out = common.run_git(repo, ["show", "--numstat", "--format=", sha, "--", *kfiles])
        churn = 0
        for sline in stat_out.splitlines():
            sp = sline.split("\t")
            if len(sp) >= 2 and sp[0].isdigit() and sp[1].isdigit():
                churn += int(sp[0]) + int(sp[1])
        if churn == 0 or churn > max_diff_lines:
            filtered.append({"commit": sha[:10], "reason": f"churn_{churn}", "subject": subject})
            continue

        # Deduplicate cherry-picks/re-commits by exact +/- diff content hash (never by subject or churn)
        raw_diff = common.run_git(repo, ["show", "--format=", "-U0", sha, "--", *kfiles])
        delta_lines = [
            ln for ln in raw_diff.splitlines()
            if ln.startswith(("+", "-")) and not ln.startswith(("+++", "---"))
        ]
        patch_hash = common.sha256_text("\n".join(delta_lines))
        if patch_hash in seen_patch_hashes:
            filtered.append({"commit": sha[:10], "reason": "duplicate_patch_content", "subject": subject})
            continue
        seen_patch_hashes.add(patch_hash)

        entry = {
            "id": f"DTS-{domain.upper()}-{sha[:10]}",
            "commit": sha,
            "short_commit": sha[:10],
            "commit_date": cdate,
            "subject": subject,
            "domain": domain,
            "files": kfiles,
            "churn_lines": churn,
        }
        if cdate >= cutoff_date:
            if len(holdout) < max_holdout:
                holdout.append(entry)
        else:
            if len(train) < max_train:
                train.append(entry)

        if len(train) >= max_train and len(holdout) >= max_holdout:
            break

    train_shas = {x["commit"] for x in train}
    holdout_shas = {x["commit"] for x in holdout}
    assert not (train_shas & holdout_shas), "Leakage detected between train and holdout"

    return {
        "schema_version": 2,
        "domain": domain,
        "repo": str(repo.resolve()),
        "cutoff_date": cutoff_date,
        "provenance": {
            "exclude_commit_files": [str(p) for p in ex_files],
            "exclude_commit_count": len(excluded_shas),
            "excluded_hits": excluded_hits,
        },
        "counts": {
            "train": len(train),
            "holdout": len(holdout),
            "filtered": len(filtered),
            "excluded_known_commits": excluded_hits,
        },
        "train": train,
        "holdout": holdout,
        "filtered_sample": filtered[:25],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect and time-split DTS/bugfix commits for a domain.")
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--cutoff-date", default="2026-01-01")
    parser.add_argument("--max-train", type=int, default=20)
    parser.add_argument("--max-holdout", type=int, default=8)
    parser.add_argument("--exclude-commits", action="append", type=Path, default=[],
                        help="Optional file(s) containing previously used commit SHAs to blacklist")
    parser.add_argument("--no-default-exclude", action="store_true", default=False,
                        help="Skip loading config/excluded_commits.txt")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    split = collect_domain_split(
        repo=args.repo,
        domain=args.domain,
        cutoff_date=args.cutoff_date,
        max_train=args.max_train,
        max_holdout=args.max_holdout,
        exclude_commit_files=args.exclude_commits,
        use_default_exclude=not args.no_default_exclude,
    )
    out_path = args.out or (common.KNOWLEDGE_DIR / "splits" / f"{args.domain}.json")
    common.atomic_write_json(out_path, split)
    print(json.dumps({"out": str(out_path), "counts": split["counts"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
