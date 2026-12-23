#!/usr/bin/env python3
"""Stage 2: Extract structured Incident Records into knowledge/evidence/<domain>.jsonl."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

FUNC_HUNK_RE = re.compile(r"^@@ .* @@\s*(.+)$")
FUNC_NAME_RE = re.compile(r"([A-Za-z_~][A-Za-z0-9_:]*)\s*\(")


def extract_diff_and_anchors(
    repo: Path, sha: str, files: list[str], max_diff_lines: int = 120,
    *, patch_ids: list[str] | None = None,
) -> tuple[str, list[str], list[str]]:
    diff_text = common.run_git(repo, ["show", "--format=", "-U3", sha, "--", *files])
    if patch_ids is not None:
        patch = common.patch_identity(diff_text)
        if patch:
            patch_ids.append(patch)
    funcs: list[str] = []
    for line in diff_text.splitlines():
        m = FUNC_HUNK_RE.match(line)
        if m:
            fm = FUNC_NAME_RE.search(m.group(1))
            if fm:
                fn = fm.group(1)
                if fn not in funcs:
                    funcs.append(fn)
    tokens = sorted(common.extract_code_tokens(diff_text))
    lines = diff_text.splitlines()
    if len(lines) > max_diff_lines:
        diff_text = "\n".join(lines[:max_diff_lines]) + f"\n... [truncated {len(lines) - max_diff_lines} lines]"
    return diff_text, funcs[:12], tokens[:25]


def load_evidence(evidence_path: Path) -> list[dict[str, Any]]:
    if not evidence_path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in evidence_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s:
            rows.append(json.loads(s))
    return rows


def link_tickets(split: dict[str, Any], tickets: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Enrich only commits present in this split. A ticket may span multiple MRs."""
    train = {row["commit"].lower() for row in split["train"]}
    held = {row["commit"].lower() for row in split.get("holdout", [])}
    linked: dict[str, dict[str, Any]] = {}
    by_ticket: dict[str, set[str]] = {}
    by_prefix = {}
    for target in train | held:
        for length in range(7, len(target) + 1):
            by_prefix.setdefault(target[:length], []).append(target)
    for ticket in tickets:
        tid = str(ticket.get("dts_id") or "").strip()
        commits = ticket.get("mr_commits")
        if not tid or not isinstance(commits, list) or not commits:
            raise ValueError("Each ticket needs dts_id and a non-empty mr_commits list")
        matched = by_ticket.setdefault(tid, set())
        for value in commits:
            sha = str(value).strip().lower()
            if not re.fullmatch("[0-9a-f]{7,40}", sha):
                raise ValueError(f"Invalid commit reference for {tid}")
            found = by_prefix.get(sha, [])
            if len(found) > 1:
                raise ValueError(f"Ambiguous commit for {tid}: {sha}")
            matched.update(found)
            if not found or found[0] not in train:
                continue
            key = found[0][:10]
            if key in linked and linked[key] != ticket:
                raise ValueError(f"Conflicting ticket metadata for {key}")
            linked[key] = ticket
        if matched & train and matched & held:
            raise ValueError(f"{tid} spans training and holdout commits")
    return linked


def _ticket_fields(ticket: dict[str, Any]) -> dict[str, Any]:
    fields = {"ticket_id":ticket.get("dts_id"), "ticket_title":ticket.get("title"),
              "symptom":ticket.get("symptom"), "trigger_conditions":ticket.get("trigger_conditions") or ticket.get("scenario"),
              "repro":ticket.get("repro"), "dev_rca":ticket.get("dev_rca"),
              "expected_result":ticket.get("expected_result"), "actual_result":ticket.get("actual_result")}
    return {key:value for key,value in fields.items() if value}


def extract_records_from_split(
    *,
    split_data: dict[str, Any],
    repo: Path,
    knowledge_dir: Path | None = None,
    max_diff_lines: int = 120,
    tickets: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    domain = str(split_data["domain"])
    ev_path = kdir / "evidence" / f"{domain}.jsonl"
    existing = load_evidence(ev_path)
    by_id = {str(r.get("id")): r for r in existing}
    # Direct imports retain a ticket-scoped ID. A Git row is separate source
    # evidence linked by its commit, never a reason to overwrite that ticket.
    by_commit = {c[:10]: r for r in existing if not r.get("ticket_import")
                 for c in (r.get("commits") or [])}
    linked = link_tickets(split_data, tickets or [])
    updated = 0

    added = 0
    skipped = 0
    for item in split_data.get("train", []):
        rid = str(item["id"])
        short_sha = str(item["commit"])[:10].lower()
        attrs = _ticket_fields(item)
        attrs.update(_ticket_fields(linked.get(short_sha, {})))
        previous = by_id.get(rid) or by_commit.get(short_sha)
        if previous:
            if not any(c.lower().startswith(short_sha) for c in previous["commits"]):
                raise ValueError(f"Incident ID {rid} already belongs to another commit")
            if attrs and any(previous.get(k) != v for k,v in attrs.items()):
                previous.update(attrs, source_quality="ticket_enriched")
                updated += 1
            else:
                skipped += 1
            continue
        files = list(item.get("files") or [])
        diff_excerpt, funcs, symbols = extract_diff_and_anchors(
            repo, str(item["commit"]), files, max_diff_lines=max_diff_lines
        )
        record = {
            "id": rid,
            "domain": domain,
            "commits": [short_sha],
            "full_commit": str(item["commit"]),
            "patch_id": item.get("patch_id"),
            "commit_date": str(item.get("commit_date") or ""),
            "source_quality": "ticket_enriched" if attrs else "commit_only",
            "title": str(item.get("subject") or ""),
            "files": files,
            "functions": funcs,
            "symbols": symbols,
            "symptom": str(item.get("symptom") or ""),
            "trigger_conditions": str(item.get("trigger_conditions") or ""),
            "repro": str(item.get("repro") or ""),
            "diff_excerpt": diff_excerpt,
            **attrs,
        }
        existing.append(record)
        by_id[rid] = by_commit[short_sha] = record
        added += 1

    reserved = load_evidence(kdir / "holdout" / "tickets.jsonl")
    if reserved:
        import incidents
        training = [r for r in incidents.records(kdir) if r["domain"] != domain] + existing
        groups = incidents.identities(training + reserved)
        if {groups[r["id"]] for r in training} & {groups[r["id"]] for r in reserved}:
            raise ValueError("Git training overlaps reserved DTS incident")
    ev_path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in existing) + ("\n" if existing else "")
    common.atomic_write_text(ev_path, text)
    return {
        "domain": domain,
        "evidence_path": str(ev_path),
        "added": added,
        "updated": updated,
        "matched_ticket_commits": len(linked),
        "skipped": skipped,
        "total": len(existing),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract structured Incident Records from a split file.")
    parser.add_argument("--split", required=True, type=Path)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--knowledge-dir", type=Path, default=None)
    parser.add_argument("--max-diff-lines", type=int, default=120)
    parser.add_argument("--tickets", type=Path, help="Local JSON list or {tickets: [...]} keyed by mr_commits")
    args = parser.parse_args(argv)

    split_data = common.load_json(args.split)
    tickets = common.load_json(args.tickets) if args.tickets else []
    if isinstance(tickets, dict):
        tickets = tickets.get("tickets")
    if not isinstance(tickets, list):
        parser.error("--tickets must contain a JSON list or an object with a tickets list")
    rep = extract_records_from_split(
        split_data=split_data,
        repo=args.repo,
        knowledge_dir=args.knowledge_dir,
        max_diff_lines=args.max_diff_lines,
        tickets=tickets,
    )
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
