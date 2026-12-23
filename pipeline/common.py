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


def patch_identity(diff: str) -> str:
    """Match exact edits even when the commit hash or hunk positions differ."""
    delta = [s for s in diff.splitlines()
             if s.startswith(("+", "-")) and not s.startswith(("+++", "---"))]
    return sha256_text("\n".join(delta)) if delta else ""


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
    """Extract the largest valid JSON object from raw LLM output (handles fenced blocks and trailing text)."""
    s = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", s, re.DOTALL)
    if fence:
        try:
            obj = json.loads(fence.group(1))
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
    decoder = json.JSONDecoder()
    best: dict[str, Any] | None = None
    best_span = -1
    idx = 0
    while True:
        start = s.find("{", idx)
        if start == -1:
            break
        try:
            obj, end = decoder.raw_decode(s, start)
            if isinstance(obj, dict) and (end - start) > best_span:
                best = obj
                best_span = end - start
            idx = end
        except json.JSONDecodeError:
            idx = start + 1
    if best is not None:
        return best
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


def invoke_llm(
    prompt: str,
    *,
    runner: str | None = None,
    model: str | None = None,
    timeout_sec: int = 240,
    max_turns: int = 1,
    disable_tools: bool = True,
) -> dict[str, Any]:
    """Agent-agnostic LLM invocation wrapper.

    Priority:
    1. Explicit `runner` argument or `DTS_KB_LLM_CMD` env var (shell command reading
       prompt from stdin and writing response text/JSON to stdout).
    2. `runner="claude"` (or default fallback when no custom runner is set) -> local Claude CLI.
    """
    cmd_spec = (runner or os.environ.get("DTS_KB_LLM_CMD") or "").strip()
    if cmd_spec and cmd_spec.lower() != "claude":
        import shlex
        import time

        argv = [
            a[1:-1] if len(a) >= 2 and a[0] == a[-1] and a[0] in ('"', "'") else a
            for a in shlex.split(cmd_spec, posix=(os.name != "nt"))
        ]
        t0 = time.monotonic()
        proc = subprocess.run(
            argv,
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
            check=False,
        )
        dur_ms = int((time.monotonic() - t0) * 1000)
        if proc.returncode != 0 or not proc.stdout.strip():
            raise RuntimeError(
                f"LLM runner failed (rc={proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}"
            )
        return {
            "result": proc.stdout.strip(),
            "usage": {},
            "total_cost_usd": 0.0,
            "duration_ms": dur_ms,
            "model_usage": {cmd_spec: {}},
            "session_id": "",
        }
    return invoke_claude_cli(
        prompt,
        model=model,
        timeout_sec=timeout_sec,
        max_turns=max_turns,
        disable_tools=disable_tools,
    )


def safe_file_slug(rel_path: str) -> str:
    norm = rel_path.replace("\\", "/").lstrip("./")
    return re.sub(r"[^A-Za-z0-9_.-]+", "__", norm)
