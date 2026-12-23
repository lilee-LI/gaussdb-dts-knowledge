"""Import complete or incremental DTS exports without a Git-log sampling cap."""
from __future__ import annotations

import datetime
import json
import re
from collections import defaultdict
from pathlib import Path

import common
import extract
import incidents


def read_export(path):
    if path.suffix.lower() == ".jsonl":
        data = [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    else:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            data = data.get("tickets")
    if not isinstance(data, list) or any(not isinstance(t, dict) for t in data):
        raise ValueError("Expected a DTS list, a tickets array or JSONL")
    return data


def _list(obj, key):
    values = obj.get(key) or []
    if not isinstance(values, list) or not all(isinstance(s, str) for s in values):
        raise ValueError(f"{key} must be an array of strings")
    return [s.strip() for s in values if s.strip()]


def _normalize(ticket, repo, cfg, git_cache, known_domains):
    tid = str(ticket.get("dts_id") or ticket.get("ticket_id") or "").strip().upper()
    if not tid:
        raise ValueError("Missing dts_id")
    fields = ("title", "symptom", "trigger_conditions", "repro", "dev_rca", "expected_result",
              "actual_result", "mechanism", "fix_shape", "severity", "version", "test_gap",
              "duplicate_of", "patch_id", "diff_excerpt", "status")
    row = {k: str(ticket[k]).strip() for k in fields if ticket.get(k)}
    for key, alt in [("trigger_conditions", "scenario"), ("dev_rca", "root_cause"), ("fix_shape", "solution")]:
        if ticket.get(alt) and not row.get(key):
            row[key] = str(ticket[alt])
    for key in ("files", "functions", "symbols"):
        row[key] = _list(ticket, key)
    date = str(ticket.get("closed_at") or ticket.get("commit_date") or ticket.get("date") or "")[:10]
    if date:
        datetime.date.fromisoformat(date)
    shas = _list(ticket, "mr_commits") or _list(ticket, "commits")
    row["commits"] = []
    row["patch_ids"] = []
    for sha in dict.fromkeys(shas):
        if not re.fullmatch("[0-9a-fA-F]{7,40}", sha):
            raise ValueError(f"Invalid MR commit for {tid}")
        if repo is not None:
            if sha not in git_cache:
                full, day = common.run_git(repo, ["show", "-s", "--format=%H %cs", sha]).strip().split()
                files = common.run_git(repo, ["diff-tree", "--root", "--no-commit-id", "--name-only", "-r", full]).splitlines()
                src = [f for f in files if f.endswith((".c", ".cpp", ".h", ".hpp"))]
                patches = []
                diff, funcs, symbols = (extract.extract_diff_and_anchors(repo, full, src, patch_ids=patches)
                                        if src else ("", [], []))
                git_cache[sha] = (full, day, src, diff, funcs, symbols, patches)
            sha, day, src, diff, funcs, symbols, patches = git_cache[sha]
            row["patch_ids"].extend(patches)
            date = max(date, day)
            row["files"].extend(src)
            row["functions"].extend(funcs)
            row["symbols"].extend(symbols)
            if diff:
                row["diff_excerpt"] = row.get("diff_excerpt", "") + "\n" + diff
        row["commits"].append(sha.lower())
    content = ("title", "symptom", "dev_rca", "diff_excerpt", "mechanism", "fix_shape", "repro")
    if not any(row.get(k) for k in content) and not (known_domains.get(tid) and row.get("status")):
        raise ValueError(f"No incident content for {tid}. Supply ticket fields or use --link-git.")
    row.update(ticket_id=tid, ticket_import=True, source_quality="ticket_enriched", commit_date=date)
    domains = set(_list(ticket, "domains"))
    if ticket.get("domain"):
        domains.add(str(ticket["domain"]))
    domains.update(common.matching_domains(row["files"], cfg))
    # Partial updates often contain just an ID and a newly filled RCA. Apply
    # shared ticket changes to every already-known scope for this ticket.
    domains.update(known_domains[tid])
    if not domains:
        domains.add("unassigned")
    known_domains[tid].update(domains)
    for dom in sorted(domains):
        incidents.valid_domain(dom)
        yield dict(row, domain=dom, id=f"DTS-{dom.upper()}-T{common.sha256_text(tid)[:20]}")


def _merge(old, new):
    """Re-exporting a ticket is an upsert. Preserve previous MR references."""
    row = dict(old)
    for key, value in new.items():
        if isinstance(value, list):
            row[key] = sorted(set(old.get(key, [])) | set(value))
        elif key == "commit_date":
            row[key] = max(value, old.get(key, ""))
        elif key == "diff_excerpt":
            parts = old.get(key, "").split("\n=== MR ===\n") if old.get(key) else []
            row[key] = "\n=== MR ===\n".join(dict.fromkeys(parts + [value]))
        elif value:
            row[key] = value
    row.setdefault("commit_date", "")
    return row


def import_tickets(path: Path, kdir: Path, *, cutoff=None, repo=None, config_dir=None):
    cfg = common.load_domains_config(config_dir)
    if cutoff:
        datetime.date.fromisoformat(cutoff)
    stored = incidents.records(kdir)
    rows = {r["id"]: r for r in stored}
    holdpath = kdir / "holdout" / "tickets.jsonl"
    held = {r["id"]: r for r in extract.load_evidence(holdpath)}
    if rows.keys() & held.keys():
        raise ValueError("Overlapping train and holdout IDs")
    prior = {**rows, **held}
    incoming, cache = {}, {}
    known_domains = defaultdict(set)
    for row in prior.values():
        if row.get("ticket_id"):
            known_domains[str(row["ticket_id"]).upper()].add(row["domain"])
    for t in read_export(path):
        for r in _normalize(t, repo, cfg, cache, known_domains):
            eid = r["id"]
            incoming[eid] = _merge(incoming.get(eid, prior.get(eid, {})), r)
    combined = {**prior, **incoming}
    # Respect existing Git holdouts even when an export only carries a short SHA.
    reserved = []
    for p in sorted((kdir / "splits").glob("*.json")):
        for r in common.load_json(p).get("holdout", []):
            reserved.append(dict(r, id=f"reserved:{len(reserved)}"))
    ids = incidents.identities([*combined.values(), *reserved])
    hold_keys = {ids[e] for e in held} | {ids[r["id"]] for r in reserved}
    if cutoff:
        for e, r in incoming.items():
            if not r.get("commit_date"):
                raise ValueError(f"Missing date for split: {e}")
            if r["commit_date"] >= cutoff:
                hold_keys.add(ids[e])
    if {ids[e] for e in rows} & hold_keys:
        raise ValueError("Linked incident spans existing training and holdout. Rebuild in a fresh knowledge directory.")
    changed_domains = set()
    for e, r in incoming.items():
        if ids[e] in hold_keys:
            held[e] = r
        elif rows.get(e) != r:
            rows[e] = r
            changed_domains.add(r["domain"])
    by_dom = defaultdict(list)
    for r in rows.values():
        by_dom[r["domain"]].append(r)
    def save(dest, values):
        common.atomic_write_text(dest, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in values))
    for dom in sorted(changed_domains):
        save(kdir / "evidence" / f"{dom}.jsonl", by_dom[dom])
    if held:
        save(holdpath, held.values())
    return {"received_tickets": len({r["ticket_id"] for r in incoming.values()}),
            "training_incidents": len({ids[e] for e in incoming} - hold_keys),
            "held_incidents": len({ids[e] for e in incoming} & hold_keys),
            "changed_domains": sorted(changed_domains)}
