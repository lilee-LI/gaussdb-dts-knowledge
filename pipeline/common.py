#!/usr/bin/env python3
"""Shared stdlib utilities for gaussdb-dts-knowledge."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = PROJECT_ROOT / "config"
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def atomic_write_json(path: Path, data: Any) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


# Historical packs use different keys for the same explanation. Normalize
# them at the one shared boundary used by both renderers and verification.
def exclusion_reason(item: dict[str, Any]) -> str:
    for name in ("rationale", "why_intentional", "statement", "invariant", "description", "reason", "detail"):
        value = item.get(name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_domains_config(config_dir: Path | None = None) -> dict[str, Any]:
    cfg = (config_dir or CONFIG_DIR) / "domains.json"
    return load_json(cfg)


def load_symbol_stoplist(config_dir: Path | None = None) -> set[str]:
    p = (config_dir or CONFIG_DIR) / "symbol_stoplist.txt"
    if not p.is_file():
        return set()
    out: set[str] = set()
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            out.add(s)
    return out


def matching_domains(files: list[str], domains_cfg: dict[str, Any]) -> list[str]:
    """Return every matched domain in stable, most-specific-first order."""
    norm = [f.replace("\\", "/").lstrip("./") for f in files]
    scores: dict[str, int] = {}
    for domain, spec in (domains_cfg.get("domains") or {}).items():
        prefixes = [p.replace("\\", "/").lstrip("./") for p in spec.get("path_prefixes", [])]
        hit = 0
        for f in norm:
            for pref in prefixes:
                if pref.endswith("/") and f.startswith(pref):
                    hit += 2
                elif f == pref:
                    hit += 3
        if hit:
            scores[domain] = hit
    return sorted(scores, key=lambda name: (-scores[name], name))


def match_domain_for_files(files: list[str], domains_cfg: dict[str, Any]) -> str:
    domains = matching_domains(files, domains_cfg)
    return domains[0] if domains else "unassigned"


def normalize_symbol(sym: str) -> set[str]:
    """Normalize C++ qualified/member symbols into matchable identifier tokens."""
    s = sym.strip()
    if not s:
        return set()
    tokens = {s}
    for part in re.split(r"::|->|\.", s):
        part = re.sub(r"[^A-Za-z0-9_]", "", part)
        if len(part) >= 3:
            tokens.add(part)
    return tokens


def extract_code_tokens(text: str) -> set[str]:
    """Extract C/C++ identifier tokens while skipping diff headers and comment lines."""
    tokens: set[str] = set()
    for line in text.splitlines():
        if line.startswith(("diff --git ", "--- ", "+++ ", "@@ ", "\\ ")):
            continue
        raw = line[1:] if line.startswith(("+", "-", " ")) else line
        stripped = raw.strip()
        if stripped.startswith(("//", "/*", "*")):
            continue
        for tok in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]{2,}\b", raw):
            tokens.add(tok)
    return tokens


def run_git(repo: Path | str, args: list[str], *, check: bool = True) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract a JSON object from raw LLM output (handles fenced ```json blocks)."""
    s = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", s, re.DOTALL)
    if fence:
        return json.loads(fence.group(1))
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end > start:
        return json.loads(s[start : end + 1])
    raise ValueError(f"No JSON object found in output: {s[:200]}")


def resolve_claude_env() -> dict[str, str]:
    env = dict(os.environ)
    if not env.get("CLAUDE_CONFIG_DIR"):
        default_dir = Path.home() / ".claude"
        if default_dir.is_dir():
            env["CLAUDE_CONFIG_DIR"] = str(default_dir)
    return env


def claude_executable() -> str:
    """Launch the actual binary behind npm's Windows shim, so a subprocess
    timeout terminates the CLI instead of just its cmd.exe parent.
    """
    resolved = shutil.which("claude") or "claude"
    wrapper = Path(resolved)
    if wrapper.suffix.lower() != ".cmd" or not wrapper.is_file():
        return resolved
    rel = r"node_modules\@anthropic-ai\claude-code\bin\claude.exe"
    target = wrapper.parent.joinpath(*rel.split("\\"))
    lines = wrapper.read_text(encoding="utf-8", errors="replace").splitlines()
    invocation = f'"%dp0%\\{rel}" %*'
    if target.is_file() and lines and " ".join(lines[-1].split()).lower() == invocation.lower():
        return str(target)
    return resolved


def invoke_claude_cli(
    prompt: str,
    *,
    model: str | None = None,
    timeout_sec: int = 240,
    max_turns: int = 1,
    disable_tools: bool = True,
) -> dict[str, Any]:
    """Invoke local Claude CLI in non-interactive print mode and return parsed envelope."""
    claude_bin = claude_executable()
    cmd = [
        claude_bin,
        "-p",
        "--output-format",
        "json",
        "--max-turns",
        str(max_turns),
    ]
    if disable_tools:
        cmd.extend(["--tools", ""])
    if model:
        cmd.extend(["--model", model])
    proc = subprocess.run(
        cmd,
        input=prompt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=resolve_claude_env(),
        timeout=timeout_sec,
        check=False,
    )
    raw = proc.stdout.strip()
    if not raw:
        raise RuntimeError(f"claude CLI returned empty stdout (rc={proc.returncode}): {proc.stderr.strip()}")
    envelope = json.loads(raw.splitlines()[-1])
    if envelope.get("is_error"):
        raise RuntimeError(
            f"claude CLI error (subtype={envelope.get('subtype')}): {envelope.get('result') or envelope.get('terminal_reason')}"
        )
    return {
        "result": str(envelope.get("result") or ""),
        "usage": envelope.get("usage") or {},
        "total_cost_usd": float(envelope.get("total_cost_usd") or 0.0),
        "duration_ms": int(envelope.get("duration_ms") or 0),
        "model_usage": envelope.get("modelUsage") or {},
        "session_id": str(envelope.get("session_id") or ""),
    }


def safe_file_slug(rel_path: str) -> str:
    norm = rel_path.replace("\\", "/").lstrip("./")
    return re.sub(r"[^A-Za-z0-9_.-]+", "__", norm)
