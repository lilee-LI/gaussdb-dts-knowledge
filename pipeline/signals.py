"""Known signals are multi-label hints, not an admission gate."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402



def load_patterns_config(config_dir: Path | None = None) -> dict[str, Any]:
    cfg_path = (config_dir or common.CONFIG_DIR) / "patterns.json"
    return common.load_json(cfg_path)


def excluded_status(record, cfg):
    status = " ".join(str(record.get("status") or "").lower().replace("_", " ").split())
    return status if status in cfg.get("excluded_ticket_statuses", []) else ""


def _is_non_reusable_subject(title: str, cfg: dict[str, Any]) -> str | None:
    for pat in cfg.get("non_reusable_subject_patterns") or []:
        if re.search(pat, title or "", re.IGNORECASE):
            return f"non_reusable_subject:{pat}"
    return None


def classify_incident(record: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    """Deterministically classify an incident record into a canonical pattern or non-reusable bucket."""
    title = str(record.get("title") or "")
    rej = _is_non_reusable_subject(title, cfg)
    if rej and not (record.get("dev_rca") or record.get("mechanism")):
        return {"reusable": False, "reason": rej, "pattern_key": None, "matched_signals": []}

    haystack = "\n".join([
        title,
        str(record.get("ticket_title") or ""),
        str(record.get("mechanism") or ""),
        str(record.get("fix_shape") or ""),
        str(record.get("symptom") or ""),
        str(record.get("trigger_conditions") or ""),
        str(record.get("dev_rca") or ""),
        " ".join(record.get("files") or []),
        " ".join(record.get("functions") or []),
        " ".join(record.get("symbols") or []),
        str(record.get("diff_excerpt") or ""),
    ])
    hay_lower = haystack.lower()

    matches = {}
    best_key: str | None = None
    best_hits: list[str] = []
    for pkey, pspec in (cfg.get("patterns") or {}).items():
        hits: list[str] = []
        for kw in pspec.get("signal_keywords") or []:
            if not kw:
                continue
            if kw.isascii() and len(kw) <= 5:
                if kw not in haystack:
                    continue
                if re.search(rf"\b{re.escape(kw)}\b", haystack):
                    hits.append(kw)
            else:
                if kw.lower() in hay_lower:
                    hits.append(kw)
        if hits:
            matches[pkey] = sorted(set(hits))
        if len(hits) > len(best_hits):
            best_key = pkey
            best_hits = hits

    if not best_key or len(best_hits) < 1:
        return {
            "reusable": False,
            "reason": "no_reusable_architectural_signal",
            "pattern_key": None,
            "matched_signals": [],
        }

    return {
        "reusable": True,
        "reason": "",
        "pattern_key": best_key,
        "matches": matches,
        "matched_signals": sorted(set(best_hits)),
    }
