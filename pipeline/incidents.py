"""Resolve evidence IDs to independent incidents before counting or sampling.

Legacy evidence is commit-scoped. Keep every original ID for reproducibility.
A ticket, explicit duplicate, shared MR or supplied patch identity links rows
transitively across domains. Short hashes are resolved only when unambiguous.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import json
import re

import common
import extract


def records(kdir: Path) -> list[dict]:
    rows = []
    for path in sorted((kdir / "evidence").glob("*.jsonl")):
        valid_domain(path.stem)
        for r in extract.load_evidence(path):
            if r.get("domain", path.stem) != path.stem:
                raise ValueError(f"Wrong domain in {path}: {r.get('id')}")
            rows.append(dict(r, domain=path.stem))
    return rows


def tickets(row):
    return {str(v).strip().upper() for v in
            (row.get("ticket_id"), row.get("dts_id"), row.get("duplicate_of"))
            if v and str(v).strip()}


def commits(row):
    vals = row.get("commits") or row.get("mr_commits") or []
    if not isinstance(vals, list):
        raise ValueError("commits must be a list")
    return {str(c).lower().strip() for c in vals + [row.get("full_commit"), row.get("commit")] if c}


def identities(rows: list[dict]) -> dict[str, str]:
    """Map source IDs to canonical groups, also used across time split boundaries."""
    parents = {}
    def root(key):
        parents.setdefault(key, key)
        while parents[key] != key:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    # Collect only prefixes that actually occur. Do not collapse full SHAs
    # with a common ten-character prefix unless a short reference requires it.
    shas = set().union(*(commits(r) for r in rows)) if rows else set()
    widths = sorted({len(c) for c in shas if 7 <= len(c) < 40})
    longer = {}
    for sha in sorted(shas, key=len, reverse=True):
        for width in widths:
            if width >= len(sha):
                break
            short = sha[:width]
            if short in shas:
                other = longer.setdefault(short, sha)
                if not other.startswith(sha):
                    raise ValueError(f"Ambiguous commit reference {short}")
    out = {}
    for r in rows:
        eid = str(r["id"])
        if eid in out:
            raise ValueError(f"Duplicate evidence ID: {eid}")
        keys = ["0:ticket:" + t for t in tickets(r)]
        keys += ["1:commit:" + longer.get(c, c) for c in commits(r)]
        patches = r.get("patch_ids") or []
        if not isinstance(patches, list):
            raise ValueError("patch_ids must be a list")
        keys += ["2:patch:" + str(p) for p in [*patches, r.get("patch_id")] if p]
        if not keys:
            keys = ["3:record:" + eid]
        roots = [root(k) for k in keys]
        winner = min(roots)
        for k in roots:
            parents[k] = winner
        out[eid] = winner
    return {eid: root(k)[2:] for eid, k in out.items()}


def digest(value):
    return common.sha256_text(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


def independent(refs, mapping):
    return {mapping.get(eid, "record:" + eid) for eid in refs}


def annotate(rows):
    ids = identities(rows)
    return [dict(r, incident_id=ids[r["id"]]) for r in rows]


def group(rows):
    by_id = defaultdict(list)
    for row in rows:
        by_id[row["incident_id"]].append(row)
    return by_id


def valid_domain(domain):
    if domain.lower() == "__global__" or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", domain):
        raise ValueError(f"Invalid domain: {domain}")
    return domain


def evidence_delta(rows, pack):
    """Use content fingerprints for v5, existing evidence IDs for v3/v4."""
    seen = set(pack.get("evidence_ids", []))
    old = (pack.get("synthesis_meta") or {}).get("evidence_hashes", {})
    return {r["incident_id"] for r in rows if r["id"] not in seen or
            (r["id"] in old and old[r["id"]] != digest(r))}
