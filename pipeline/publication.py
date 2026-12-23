"""Stage reviewed, additive changes. Never replace a pack with a model response."""
from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import tempfile

import common
import incidents
import okf
import verify

SECTIONS = ("items", "test_recipes", "exclusions")


def load(path, tier, domain=""):
    src = okf.resolve_pack_path(path.parent, path.stem)
    if src:
        return okf.load_knowledge_pack(src)
    return {"tier": tier, "domain": domain, "items": [], "schema_version": 5}


def save(path, doc):
    doc.pop("timestamp", None)
    doc["content_sha256"] = incidents.digest({s: doc.get(s, []) for s in SECTIONS})
    okf.write_okf_pack(path, doc)
    parsed = okf.load_knowledge_pack(path)
    for section in SECTIONS:
        def content(pack):
            return [(r.get("id"), sorted(r.get("evidence", []))) for r in pack.get(section, [])]
        if sorted(content(doc)) != sorted(content(parsed)):
            raise ValueError(f"Lossy Markdown conversion in {path.name}/{section}")


def merge(kdir, domain, changes, source_hashes, head):
    """Upsert individual rule IDs. No implicit retirement, even on cold start."""
    pending = {}
    for section, item in changes:
        file = item.get("file")
        if domain == "__global__":
            path, tier = kdir / "global/knowledge.md", "L1_global"
        elif file:
            path, tier = kdir / "files" / (common.safe_file_slug(file) + ".md"), "L3_file"
        else:
            path, tier = kdir / "domains" / domain / "knowledge.md", "L2_domain"
        if path not in pending:
            pending[path] = load(path, tier, "" if domain == "__global__" else domain)
        doc = pending[path]
        if file:
            if doc.get("file", file) != file:
                raise ValueError("L3 path collision")
            doc.update(file=file, domains=sorted(set(doc.get("domains", [doc["domain"]])) | {domain}))
            item["source_domain"] = domain
        entries = doc.setdefault(section, [])
        prev = next((i for i in entries if i["id"] == item["id"]), None)
        if prev is not None:
            if prev.get("pattern_key") != item["pattern_key"] or (file and prev.get("source_domain", doc["domain"]) != domain):
                raise ValueError(f"ID already owned by another pattern: {item['id']}")
            entries[entries.index(prev)] = item
        else:
            entries.append(item)
        if tier == "L2_domain":
            doc["evidence_ids"] = sorted(set(doc.get("evidence_ids", [])) | set(item["evidence"]))
            meta = doc.setdefault("synthesis_meta", {})
            meta.setdefault("evidence_hashes", {}).update({e: source_hashes[e] for e in item["evidence"]})
            meta["latest_update"] = "reviewed_pattern"
    for path, doc in pending.items():
        doc.update(schema_version=5, last_verified=head)
        save(path, doc)


def _commit(stage, kdir):
    """Same-volume replacement, state last. Restore original bytes on any write failure."""
    paths = [p for p in stage.rglob("*") if p.is_file() and p.relative_to(stage).parts[0] != "evidence"]
    saved = {}
    try:
        for p in sorted(paths, key=lambda f: (f.name == "learning_state.json", str(f))):
            dest = kdir / p.relative_to(stage)
            before = dest.read_bytes() if dest.is_file() else None
            if p.read_bytes() == before:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            saved[dest] = before
            p.replace(dest)
    except BaseException:
        for dest, previous in reversed(list(saved.items())):
            if previous is None:
                dest.unlink(missing_ok=True)
            elif not dest.is_file() or dest.read_bytes() != previous:
                dest.write_bytes(previous)
        raise


@contextmanager
def transaction(kdir: Path, repo: Path, *, min_evidence=2, config_dir=None):
    kdir.mkdir(parents=True, exist_ok=True)
    lock = kdir / ".publish.lock"
    with lock.open("x", encoding="utf-8"):
        pass
    try:
        with tempfile.TemporaryDirectory(dir=kdir.parent, prefix=".dts-stage-") as td:
            stage = Path(td)
            for folder in ("global", "domains", "files", "evidence"):
                if (kdir / folder).is_dir():
                    shutil.copytree(kdir / folder, stage / folder)
            yield stage
            okf.rebuild_okf_indexes(stage)
            result = verify.verify_knowledge(repo=repo, knowledge_dir=stage, config_dir=config_dir,
                                             require_witness=True, min_evidence=min_evidence)
            if result["failures"] or result["advisories"]:
                raise ValueError("Publication rejected: " + json.dumps(
                    result["failures"] + result["advisories"], ensure_ascii=False))
            _commit(stage, kdir)
    finally:
        lock.unlink(missing_ok=True)
