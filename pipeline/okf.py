#!/usr/bin/env python3
"""Open Knowledge Format (OKF v0.1) Markdown serializer, parser, and index builder.

Zero external dependencies (Python 3 stdlib only).
Each formal knowledge pack (L1 global / L2 domain / L3 file) is stored as a
single OKF-compliant `.md` file with YAML frontmatter + structured Markdown body,
plus progressive-disclosure `index.md` files (`okf_version: "0.1"` at root).
"""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path
from typing import Any

import common

RESERVED_FILENAMES = {"index.md", "log.md"}

SECTION_ITEMS_RE = re.compile(r"^##\s+(核心约束|变更联动矩阵|核心状态机与并发)")
SECTION_CHANGE_IMPACT_RE = re.compile(r"^##\s+变更联动矩阵")
SECTION_STATE_CONC_RE = re.compile(r"^##\s+核心状态机与并发")
SECTION_RECIPES_RE = re.compile(r"^##\s+高危(测试配方|自测/回归场景)")
SECTION_EXCLUSIONS_RE = re.compile(r"^##\s+(误报豁免|反直觉禁忌)")
ITEM_HEADER_RE = re.compile(r"^###\s+\[([^\]]+)\]\s*(.*)$")
EXCLUSION_LINE_RE = re.compile(r"^-\s+\*\*\[([^\]]+)\]\s*(.*?)\*\*[：:]\s*(.*)$")
BULLET_FIELD_RE = re.compile(r"^\s*-\s+\*\*([^*]+?)\*\*[：:]\s*(.*)$")


def _yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if value is None:
        return "null"
    return json.dumps(str(value), ensure_ascii=False)


def _dump_frontmatter(meta: dict[str, Any]) -> str:
    lines = ["---"]
    for key, val in meta.items():
        if val is None:
            continue
        if isinstance(val, list):
            if not val:
                lines.append(f"{key}: []")
            else:
                lines.append(f"{key}:")
                for elem in val:
                    lines.append(f"  - {_yaml_scalar(elem)}")
        elif isinstance(val, dict):
            lines.append(f"{key}: {json.dumps(val, ensure_ascii=False, sort_keys=True)}")
        else:
            lines.append(f"{key}: {_yaml_scalar(val)}")
    lines.append("---")
    return "\n".join(lines)


def _parse_yaml_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s:
        return ""
    if s == "true":
        return True
    if s == "false":
        return False
    if s == "null":
        return None
    if s.startswith(("{", "[", '"')) or re.fullmatch(r"-?\d+(?:\.\d+)?", s):
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            pass
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1]
    return s


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter and return (metadata_dict, markdown_body)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx == -1:
        return {}, text

    meta: dict[str, Any] = {}
    current_list_key: str | None = None
    for line in lines[1:end_idx]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if current_list_key is not None and re.match(r"^\s+-\s+", line):
            item_val = re.sub(r"^\s+-\s+", "", line, count=1)
            meta[current_list_key].append(_parse_yaml_scalar(item_val))
            continue
        current_list_key = None
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        key = key.strip()
        rest = rest.strip()
        if not rest:
            meta[key] = []
            current_list_key = key
        else:
            meta[key] = _parse_yaml_scalar(rest)
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\r\n")
    return meta, body


def _strip_code_ticks(s: str) -> str:
    t = s.strip()
    if len(t) >= 2 and t[0] == "`" and t[-1] == "`":
        return t[1:-1].strip()
    return t


def _split_csv_list(s: str) -> list[str]:
    raw = _strip_code_ticks(s)
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def _fmt_val(v: Any) -> str:
    if isinstance(v, list):
        return "；".join(str(x) for x in v)
    return str(v or "")


def render_okf_pack(doc: dict[str, Any]) -> str:
    """Serialize a knowledge pack dict (L1/L2/L3) into a pure OKF v0.1 Markdown document."""
    tier = str(doc.get("tier") or "L2_domain")
    domain = str(doc.get("domain") or "")
    target_file = str(doc.get("file") or "")
    items = list(doc.get("items") or [])
    test_recipes = list(doc.get("test_recipes") or [])
    exclusions = list(doc.get("exclusions") or [])

    if tier == "L1_global":
        okf_type = "GlobalKnowledge"
        title = "L1 通用知识（Global）"
        subtitle = "全仓生效的本仓私有约束，编码/Review/挖洞默认加载。"
        desc = f"全仓生效的本仓私有约束（{len(items)} 条核心约束）。"
        tags = ["gaussdb", "tier/l1-global"]
    elif tier == "L3_file":
        okf_type = "FileKnowledge"
        title = f"L3 文件知识 · {target_file}"
        subtitle = "仅当精确触及该文件时按需挂载。"
        desc = f"绑定到 {target_file} 的局部约束（{len(items)} 条约束）。"
        doms = list(doc.get("domains") or ([domain] if domain else []))
        tags = ["gaussdb", "tier/l3-file", *[f"domain/{d}" for d in doms]]
    else:
        okf_type = "DomainKnowledge"
        title = f"L2 责任田知识 · {domain}"
        subtitle = "精确落到该责任田模块时引用。"
        desc = (
            f"{domain} 责任田知识（{len(items)} 条约束，"
            f"{len(test_recipes)} 条测试配方，{len(exclusions)} 条误报豁免）。"
        )
        tags = ["gaussdb", "tier/l2-domain", f"domain/{domain}"]

    timestamp = str(
        doc.get("timestamp")
        or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    )

    frontmatter: dict[str, Any] = {
        "type": okf_type,
        "title": title,
        "description": desc,
        "tags": tags,
        "timestamp": timestamp,
        "schema_version": int(doc.get("schema_version") or 1),
        "tier": tier,
    }
    if domain:
        frontmatter["domain"] = domain
    if doc.get("domains"):
        frontmatter["domains"] = list(doc["domains"])
    if target_file:
        frontmatter["file"] = target_file
    if doc.get("last_verified"):
        frontmatter["last_verified"] = str(doc["last_verified"])
    if doc.get("content_sha256"):
        frontmatter["content_sha256"] = str(doc["content_sha256"])
    if "evidence_ids" in doc:
        frontmatter["evidence_ids"] = list(doc.get("evidence_ids") or [])
    if doc.get("synthesis_meta"):
        frontmatter["synthesis_meta"] = doc["synthesis_meta"]

    lines = [_dump_frontmatter(frontmatter), "", f"# {title}", "", f"> {subtitle}", ""]

    def _emit_item_block(it: dict[str, Any]) -> None:
        lines.append(f"### [{it['id']}] {it['title']}")
        if it.get("pattern_key"):
            lines.append(f"- **模式键**：`{it['pattern_key']}`")
        if it.get("source_domains"):
            lines.append(f"- **跨模块来源**：`{', '.join(it['source_domains'])}`")
        elif it.get("source_domain"):
            lines.append(f"- **来源域**：`{it['source_domain']}`")
        if it.get("file"):
            lines.append(f"- **文件**：`{it['file']}`")
        if it.get("paths"):
            lines.append(f"- **路径**：`{', '.join(it['paths'])}`")
        if it.get("symbols"):
            lines.append(f"- **符号**：`{', '.join(it['symbols'])}`")
        if it.get("trigger_pattern"):
            lines.append(f"- **改动触发点**：{it['trigger_pattern']}")
        lines.append(f"- **联动/约束**：{it.get('invariant', '')}")
        if it.get("dev_check"):
            lines.append(f"- **自检清单**：{it['dev_check']}")
        if it.get("negative_control"):
            lines.append(f"- **豁免/边界（防误报）**：{it['negative_control']}")
        if it.get("examples"):
            lines.append(f"- **历史佐证（仅作示例）**：{_fmt_val(it['examples'])}")
        if it.get("witness"):
            lines.append(f"- **见证**：`{it['witness']}`")
        if it.get("evidence"):
            lines.append(f"- **证据**：{', '.join(it['evidence'])}")
        lines.append("")

    if items:
        has_playbook_cats = any(it.get("category") in ("change_impact", "state_and_concurrency") for it in items)
        if has_playbook_cats:
            ci_items = [it for it in items if it.get("category") == "change_impact"]
            sc_items = [it for it in items if it.get("category") == "state_and_concurrency"]
            other_items = [it for it in items if it.get("category") not in ("change_impact", "state_and_concurrency")]
            if ci_items:
                lines.append("## 变更联动矩阵（改 A 必同步检查 B/C/D）")
                lines.append("")
                for it in ci_items:
                    _emit_item_block(it)
            if sc_items:
                lines.append("## 核心状态机与并发/锁序边界")
                lines.append("")
                for it in sc_items:
                    _emit_item_block(it)
            if other_items:
                lines.append("## 核心约束（Dev / Review）")
                lines.append("")
                for it in other_items:
                    _emit_item_block(it)
        else:
            lines.append("## 核心约束（Dev / Review）")
            lines.append("")
            for it in items:
                _emit_item_block(it)

    if test_recipes:
        lines.append("## 高危自测/回归场景清单（Test / Self-Check）")
        lines.append("")
        for idx, tr in enumerate(test_recipes, start=1):
            tid = tr.get("id") or f"TST-{idx:03d}"
            lines.append(f"### [{tid}] {tr.get('feature_combo', '')}")
            lines.append(f"- **通道 (`runtime_lane`)**：`{tr.get('runtime_lane', 'sql')}`")
            lines.append(f"- **前置条件**：{_fmt_val(tr.get('preconditions'))}")
            lines.append(f"- **边界构造**：{_fmt_val(tr.get('boundary_inputs'))}")
            lines.append(f"- **判定预言机 (`oracle`)**：{_fmt_val(tr.get('oracle'))}")
            if tr.get("pattern_key"):
                lines.append(f"- **模式键**：`{tr['pattern_key']}`")
            if tr.get("evidence"):
                lines.append(f"- **证据**：{', '.join(tr['evidence'])}")
            lines.append("")

    if exclusions:
        lines.append("## 反直觉禁忌 & 不可动设计（Why-Not / Exclusions）")
        lines.append("")
        for idx, ex in enumerate(exclusions, start=1):
            eid = ex.get("id") or f"EXC-{idx:03d}"
            desc_ex = common.exclusion_reason(ex)
            lines.append(f"- **[{eid}] {ex.get('title', '')}**：{desc_ex}")
            if ex.get("pattern_key"):
                lines.append(f"  - **模式键**：`{ex['pattern_key']}`")
            if ex.get("evidence"):
                lines.append(f"  - **证据**：{', '.join(ex['evidence'])}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def parse_okf_pack(text: str) -> dict[str, Any]:
    """Parse an OKF v0.1 Markdown knowledge pack back into the canonical dict structure."""
    meta, body = parse_frontmatter(text)
    doc: dict[str, Any] = {
        "schema_version": int(meta.get("schema_version") or 1),
        "tier": str(meta.get("tier") or ""),
        "type": str(meta.get("type") or ""),
        "title": str(meta.get("title") or ""),
        "description": str(meta.get("description") or ""),
        "tags": list(meta.get("tags") or []),
        "timestamp": str(meta.get("timestamp") or ""),
    }
    for key in ("domain", "domains", "file", "last_verified", "content_sha256", "evidence_ids", "synthesis_meta"):
        if key in meta:
            doc[key] = meta[key]

    items: list[dict[str, Any]] = []
    test_recipes: list[dict[str, Any]] = []
    exclusions: list[dict[str, Any]] = []

    section: str | None = None
    item_category: str | None = None
    cur_item: dict[str, Any] | None = None
    cur_recipe: dict[str, Any] | None = None
    cur_exclusion: dict[str, Any] | None = None

    def _flush() -> None:
        nonlocal cur_item, cur_recipe, cur_exclusion
        if cur_item is not None:
            items.append(cur_item)
            cur_item = None
        if cur_recipe is not None:
            test_recipes.append(cur_recipe)
            cur_recipe = None
        if cur_exclusion is not None:
            exclusions.append(cur_exclusion)
            cur_exclusion = None

    for line in body.splitlines():
        if SECTION_ITEMS_RE.match(line):
            _flush()
            section = "items"
            if SECTION_CHANGE_IMPACT_RE.match(line):
                item_category = "change_impact"
            elif SECTION_STATE_CONC_RE.match(line):
                item_category = "state_and_concurrency"
            else:
                item_category = None
            continue
        if SECTION_RECIPES_RE.match(line):
            _flush()
            section = "recipes"
            continue
        if SECTION_EXCLUSIONS_RE.match(line):
            _flush()
            section = "exclusions"
            continue

        if section == "items":
            hm = ITEM_HEADER_RE.match(line)
            if hm:
                _flush()
                cur_item = {
                    "id": hm.group(1).strip(),
                    "title": hm.group(2).strip(),
                    "paths": [],
                    "symbols": [],
                    "invariant": "",
                    "evidence": [],
                }
                if item_category:
                    cur_item["category"] = item_category
                if doc.get("last_verified"):
                    cur_item["last_verified"] = doc["last_verified"]
                continue
            if cur_item is not None:
                fm = BULLET_FIELD_RE.match(line)
                if fm:
                    label, val = fm.group(1).strip(), fm.group(2).strip()
                    if label == "模式键":
                        cur_item["pattern_key"] = _strip_code_ticks(val)
                    elif label == "跨模块来源":
                        cur_item["source_domains"] = _split_csv_list(val)
                    elif label == "来源域":
                        cur_item["source_domain"] = _strip_code_ticks(val)
                    elif label == "文件":
                        cur_item["file"] = _strip_code_ticks(val)
                    elif label == "路径":
                        cur_item["paths"] = _split_csv_list(val)
                    elif label == "符号":
                        cur_item["symbols"] = _split_csv_list(val)
                    elif label in ("适用触发特征", "改动触发点"):
                        cur_item["trigger_pattern"] = val
                    elif label in ("约束", "联动/约束"):
                        cur_item["invariant"] = val
                    elif label in ("研发检查", "自检清单"):
                        cur_item["dev_check"] = val
                    elif label.startswith(("负对照", "豁免/边界")):
                        cur_item["negative_control"] = val
                    elif label.startswith(("历史案例", "历史佐证")):
                        cur_item["examples"] = val
                    elif label == "见证":
                        cur_item["witness"] = _strip_code_ticks(val)
                    elif label == "证据":
                        cur_item["evidence"] = _split_csv_list(val)

        elif section == "recipes":
            hm = ITEM_HEADER_RE.match(line)
            if hm:
                _flush()
                cur_recipe = {
                    "id": hm.group(1).strip(),
                    "feature_combo": hm.group(2).strip(),
                    "runtime_lane": "sql",
                    "preconditions": "",
                    "boundary_inputs": "",
                    "oracle": "",
                    "evidence": [],
                }
                continue
            if cur_recipe is not None:
                fm = BULLET_FIELD_RE.match(line)
                if fm:
                    label, val = fm.group(1).strip(), fm.group(2).strip()
                    if label == "模式键":
                        cur_recipe["pattern_key"] = _strip_code_ticks(val)
                    elif label.startswith("通道"):
                        cur_recipe["runtime_lane"] = _strip_code_ticks(val)
                    elif label == "前置条件":
                        cur_recipe["preconditions"] = val
                    elif label == "边界构造":
                        cur_recipe["boundary_inputs"] = val
                    elif label.startswith("判定预言机"):
                        cur_recipe["oracle"] = val
                    elif label == "证据":
                        cur_recipe["evidence"] = _split_csv_list(val)

        elif section == "exclusions":
            em = EXCLUSION_LINE_RE.match(line)
            if em:
                _flush()
                cur_exclusion = {
                    "id": em.group(1).strip(),
                    "title": em.group(2).strip(),
                    "rationale": em.group(3).strip(),
                    "evidence": [],
                }
                continue
            if cur_exclusion is not None:
                fm = BULLET_FIELD_RE.match(line)
                if fm and fm.group(1).strip() == "模式键":
                    cur_exclusion["pattern_key"] = _strip_code_ticks(fm.group(2))
                if fm and fm.group(1).strip() == "证据":
                    cur_exclusion["evidence"] = _split_csv_list(fm.group(2).strip())

    _flush()

    doc["items"] = items
    if doc["tier"] == "L2_domain" or test_recipes:
        doc["test_recipes"] = test_recipes
    if doc["tier"] in ("L1_global", "L2_domain") or exclusions:
        doc["exclusions"] = exclusions
    return doc


def write_okf_pack(path: Path, doc: dict[str, Any]) -> None:
    common.atomic_write_text(path, render_okf_pack(doc))


def load_knowledge_pack(path: Path) -> dict[str, Any]:
    """Load a knowledge pack from OKF `.md` (preferred) or legacy `.json`."""
    if path.suffix.lower() == ".json":
        return common.load_json(path)
    return parse_okf_pack(path.read_text(encoding="utf-8"))


def resolve_pack_path(base_dir: Path, stem: str = "knowledge") -> Path | None:
    """Resolve `<stem>.md` first, falling back to legacy `<stem>.json` if present."""
    md = base_dir / f"{stem}.md"
    if md.is_file():
        return md
    js = base_dir / f"{stem}.json"
    if js.is_file():
        return js
    return None


def iter_l3_pack_paths(files_dir: Path) -> list[Path]:
    """List L3 knowledge pack files (OKF `.md`, excluding reserved `index.md`, with `.json` fallback)."""
    if not files_dir.is_dir():
        return []
    seen_stems: set[str] = set()
    out: list[Path] = []
    for p in sorted(files_dir.glob("*.md")):
        if p.name.lower() in RESERVED_FILENAMES:
            continue
        seen_stems.add(p.stem)
        out.append(p)
    for p in sorted(files_dir.glob("*.json")):
        if p.stem not in seen_stems:
            out.append(p)
    return out


def rebuild_okf_indexes(knowledge_dir: Path | None = None) -> dict[str, str]:
    """Generate OKF v0.1 progressive-disclosure `index.md` files across knowledge/."""
    kdir = knowledge_dir or common.KNOWLEDGE_DIR
    written: dict[str, str] = {}

    # 1. Root index.md (the ONLY index with okf_version frontmatter per OKF §11)
    subdirs: list[tuple[str, str]] = []
    if (kdir / "global").is_dir():
        subdirs.append(("global", "L1 通用知识：全仓生效的本仓私有约束"))
    if (kdir / "domains").is_dir():
        subdirs.append(("domains", "L2 责任田知识：按模块归纳的跨文件耦合、测试配方与误报豁免"))
    if (kdir / "files").is_dir():
        subdirs.append(("files", "L3 文件知识：绑定到具体源码文件的局部雷区"))

    root_lines = [
        "---",
        'okf_version: "0.1"',
        "---",
        "",
        "# GaussDB DTS Knowledge",
        "",
        "# Subdirectories",
        "",
    ]
    for name, desc in subdirs:
        root_lines.append(f"* [{name}]({name}/index.md) - {desc}")
    root_lines.append("")
    common.atomic_write_text(kdir / "index.md", "\n".join(root_lines))
    written["root"] = str(kdir / "index.md")

    # 2. global/index.md
    gdir = kdir / "global"
    if gdir.is_dir():
        glines = ["# L1 通用知识（Global）", ""]
        gp = resolve_pack_path(gdir)
        if gp and gp.suffix == ".md":
            gdoc = load_knowledge_pack(gp)
            glines.append(f"* [{gdoc.get('title') or 'L1 通用知识'}]({gp.name}) - {gdoc.get('description') or ''}")
        glines.append("")
        common.atomic_write_text(gdir / "index.md", "\n".join(glines))
        written["global"] = str(gdir / "index.md")

    # 3. domains/index.md
    ddir = kdir / "domains"
    if ddir.is_dir():
        dlines = ["# L2 责任田知识（Domains）", ""]
        for sub in sorted(ddir.iterdir()):
            if not sub.is_dir():
                continue
            dp = resolve_pack_path(sub)
            if dp and dp.suffix == ".md":
                ddoc = load_knowledge_pack(dp)
                dlines.append(f"* [{ddoc.get('title') or sub.name}]({sub.name}/{dp.name}) - {ddoc.get('description') or ''}")
        dlines.append("")
        common.atomic_write_text(ddir / "index.md", "\n".join(dlines))
        written["domains"] = str(ddir / "index.md")

    # 4. files/index.md
    fdir = kdir / "files"
    if fdir.is_dir():
        flines = ["# L3 文件知识（Files）", ""]
        for fp in iter_l3_pack_paths(fdir):
            if fp.suffix != ".md":
                continue
            fdoc = load_knowledge_pack(fp)
            flines.append(f"* [{fdoc.get('title') or fp.stem}]({fp.name}) - {fdoc.get('description') or ''}")
        flines.append("")
        common.atomic_write_text(fdir / "index.md", "\n".join(flines))
        written["files"] = str(fdir / "index.md")

    return written
