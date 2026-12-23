---
name: gaussdb-dts-knowledge
description: >
  Agent-agnostic GaussDB/openGauss DTS knowledge distillation, OKF v0.1 Module & Core-File
  Engineering Playbook management, tiered routing, and verification skill. Use when distilling
  historical DTS tickets or bugfix commits into anti-overfitting Change-Impact Matrices,
  State-Machine/Concurrency Boundaries, Why-Not Exclusions, and High-Risk Self-Test Checklists;
  when auto-promoting cross-domain patterns to L1 Global Knowledge; when routing L1/L2/L3 OKF
  knowledge for coding, PR diff review, test design, or blind bug-digging; or when validating
  knowledge effectiveness via the `dts-kb-eval` sub-skill. Works with any host agent (no Claude CLI required).
---

# GaussDB DTS Knowledge — Agent-Agnostic Playbook Skill (v3)

This repository is a self-contained, zero-dependency (Python 3 stdlib) Agent Skill that turns
historical GaussDB/openGauss DTS tickets and bugfix commits into **OKF v0.1 pure-Markdown
Engineering Playbooks** (`knowledge/index.md` → L1 Global / L2 Module / L3 Core-File).

**Core Philosophy — Engineering Playbooks, NEVER Patch Diaries**:
- **Do NOT summarize already-merged bugfixes** ("function X fixed bug Y"). That code is already
  in HEAD and has zero reference value.
- Use historical DTS strictly as **diagnostic probes** to surface hidden constraints a developer
  cannot see from a single function:
  1. **变更联动矩阵 (`change_impact`)**: When adding/modifying X, what hidden catalogs, caches,
     storage variants (row / partition / subpartition / `SEGMENT_PAGE` / `CStore` / `IMCS`), or
     compat modes (A/B/D) must be updated/checked together?
  2. **核心状态机与并发/锁序边界 (`state_and_concurrency`)**: Non-obvious state transitions, lock
     ordering, `g_instance / t_thrd / u_sess` lifecycle boundaries, and abort/exit cleanup rules.
  3. **反直觉禁忌 & 不可动设计 (`exclusions` / Why-Not)**: Intentional quirks that look like bugs
     so developers/AI do not break them during refactoring.
  4. **高危自测/回归场景清单 (`test_recipes`)**: Orthogonal feature combinations that must be
     self-tested before submitting an MR.
- **Anti-Overfitting & Tier Discipline**:
  - Reject typos, codecheck/style, and one-off bugs via `pipeline/cluster.py`.
  - Every L1/L2/L3 rule MUST be backed by **`>= 2` distinct incident IDs** (`--min-evidence 2`).
    Single-incident reusable patterns stay in `knowledge/incubator.json` until corroborated.
  - **L3 Core-File Discipline**: Emit L3 ONLY for giant, high-churn core files (e.g. `tablecmds.cpp`,
    `guc.cpp`, `ss_dms_callback.cpp`). Fold normal/small files into their L2 Module Playbook.
  - **Cross-Domain Auto-Promotion**: Patterns recurring across `>= 2` domains are automatically
    promoted to **L1 Global Knowledge** via `cluster.py` + `synthesize.py --promoted-l1`.
  - **Enrich, Don't Append**: When updating an existing domain Playbook with new DTS, read the
    existing `knowledge/domains/<DOMAIN>/knowledge.md` first and **enrich/calibrate** its existing
    matrices/boundaries rather than appending fragmented sticky notes.
- **100% Agent-Agnostic**: Python scripts do all deterministic work (git collection, time splits,
  clustering, witness anchoring, OKF `.md` + `index.md` generation, strict verification); **the
  current host Agent itself** performs synthesis and review (no `claude` CLI required). Optional
  unattended CLI runs accept `--runner "<cmd>"` or env `DTS_KB_LLM_CMD`.

Let `SKILL_ROOT` be the directory containing this `SKILL.md`.

---

## Workflow 1A: Historical Cold-Start (20,000+ DTS Big-Data Statistical Mining)

Use once when onboarding a large historical DTS archive to build the repository baseline Playbooks:
1. **Ingest & Clean (0 LLM)**: Run `collect.py` + `extract.py --tickets <all_dts.json>`, then run
   `pipeline/mine.py` to filter typos/coding mistakes and compute four objective statistical artifacts
   (`knowledge/mining_report.json` & `mining_report.md`):
   - **Co-change coupling graph** (`Support`, `P(B|A)`) → mathematical skeleton for Change-Impact Matrices;
   - **File/function defect hotspots** → objectively selects the Top giant core files worthy of L3;
   - **Orthogonal Feature × Feature failure matrix** → objective ranking for High-Risk Self-Test Checklists;
   - **Representative cluster sampling** (`sample_representatives`, preferring A-grade `ticket_enriched`
     records across distinct functions) so synthesis scales cleanly to 20k+ tickets.
   ```bash
   python "$SKILL_ROOT/pipeline/mine.py"
   python "$SKILL_ROOT/pipeline/cluster.py"
   ```
2. **Targeted Synthesis**: Run `synthesize.py` per domain (automatically injects `mining_report.json`
   couplings & feature matrices into the prompt) and `synthesize.py --promoted-l1` for cross-domain L1.
3. **Skeptic Fact-Check & Strict Verification**: Run `factcheck.py`, `clean.py --min-evidence 2 --apply`,
   and `verify.py --repo <REPO> --require-witness --min-evidence 2 --strict`.

---

## Workflow 1B: Weekly Incremental Batch Sync (Ongoing Operations)

Run once per week on newly closed DTS tickets — **never rewrite from scratch, never emit 1-ticket sticky notes**:
```bash
# 1. Append this week's new tickets/commits via collect.py + extract.py
# 2. Run weekly sync (0 LLM dry-run: cleans noise, checks >=5 learnable delta queue,
#    detects newly promoted L1 patterns, runs full-repo witness anti-rot check, writes weekly digest):
python "$SKILL_ROOT/pipeline/weekly_sync.py" --repo <OPENGAUSS_REPO> --min-delta 5 --min-evidence 2

# Optional unattended weekly execution (enriches ONLY queued domains + newly promoted L1):
python "$SKILL_ROOT/pipeline/weekly_sync.py" --repo <OPENGAUSS_REPO> --min-delta 5 --min-evidence 2 --execute --apply-prune
```

---

## Workflow 1 (Detailed Step-by-Step Reference): Learn & Update a Module Playbook

Trigger when ingesting new DTS tickets or building/updating a responsibility domain
(configured in `config/domains.json`).

### Step 1 — Collect & Time-Split (0 LLM calls)
```bash
python "$SKILL_ROOT/pipeline/collect.py" \
  --repo <OPENGAUSS_REPO> \
  --domain <DOMAIN> \
  --max-train 30 \
  --max-holdout 8
```

### Step 2 — Extract Structured Incident Records (0 LLM calls)
Optionally pass `--tickets <tickets.json>` to enrich `commit_only` records with real DTS fields.
```bash
python "$SKILL_ROOT/pipeline/extract.py" \
  --split "$SKILL_ROOT/knowledge/splits/<DOMAIN>.json" \
  --repo <OPENGAUSS_REPO>
```

### Step 3 — Auto-Clean Non-Learnable DTS, Cluster & Check Cross-Domain Promotion (0 LLM calls)
Enforce **宁缺毋滥 (quality over quantity)** — automatically reject typos, trivial coding mistakes
(missing `return`, bare NULL checks, wrong variable names), log/comment-only diffs, and records
with no GaussDB-specific architectural signal:
```bash
python "$SKILL_ROOT/pipeline/clean.py" --repo <OPENGAUSS_REPO> --min-evidence 2
python "$SKILL_ROOT/pipeline/cluster.py"
```
Inspect the output (`knowledge/clusters.json` & `knowledge/incubator.json`):
- `rejected_non_learnable` / `rejected_non_reusable`: typos, coding mistakes, isolated noise — **NEVER learn from these**.
- `incubating_clusters`: support `< 2` — wait for corroborating DTS (if a domain has no qualified clusters, output 0 rules rather than forcing junk!).
- `promoted_L1`: patterns recurring across `>= 2` domains — run Step 5 to refresh L1 Global.

### Step 4 — Export Prompt, Synthesize Playbook as Host Agent & Apply Deterministically
1. If `knowledge/domains/<DOMAIN>/knowledge.md` already exists, read it first so you **enrich**
   existing matrices instead of duplicating entries.
2. Export the domain synthesis prompt (0 LLM calls):
   ```bash
   python "$SKILL_ROOT/pipeline/synthesize.py" \
     --domain <DOMAIN> \
     --max-records 0 \
     --export-prompt /tmp/synth_prompt_<DOMAIN>.txt
   ```
3. **You (the host Agent)** synthesize a Playbook JSON to `/tmp/synth_out_<DOMAIN>.json`:
   - Every L2/L3 item MUST include `category` (`"change_impact"` or `"state_and_concurrency"`),
     `pattern_key`, `trigger_pattern`, `invariant`, `dev_check`, `negative_control`, `examples`,
     and **`>= 2` distinct `evidence` IDs**.
   - Emit L3 ONLY for giant high-churn core files; omit small files.
   - Never fabricate line numbers (`witness` is anchored deterministically against `<OPENGAUSS_REPO>`).
4. Apply deterministically (validates evidence IDs, anchors `witness` on repo HEAD, cleans stale
   L3 files, writes pure OKF `.md` and refreshes all `index.md`):
   ```bash
   python "$SKILL_ROOT/pipeline/synthesize.py" \
     --domain <DOMAIN> \
     --repo <OPENGAUSS_REPO> \
     --max-records 0 \
     --input-json /tmp/synth_out_<DOMAIN>.json
   ```

### Step 5 — Refresh Cross-Domain Promoted L1 Global Playbook (when `promoted_L1` changed)
```bash
python "$SKILL_ROOT/pipeline/synthesize.py" \
  --promoted-l1 \
  --repo <OPENGAUSS_REPO> \
  --input-json /tmp/promoted_l1.json
```
*(Or omit `--input-json` with `--runner "<cmd>"` in unattended CLI mode.)*

### Step 6 — Independent Skeptic Fact-Check Gate (Semantic Accuracy)
Deterministic scripts verify paths, evidence IDs, and witness lines, but **an independent Skeptic
pass** is required to catch semantic over-generalization, inverted boolean polarity, or claims not
supported by the actual diffs and HEAD source code:
1. Export the self-contained Skeptic audit prompt (bundles each rule + cited diffs + HEAD source window):
   ```bash
   python "$SKILL_ROOT/pipeline/factcheck.py" \
     --pack "$SKILL_ROOT/knowledge/domains/<DOMAIN>/knowledge.md" \
     --repo <OPENGAUSS_REPO> \
     --export-prompt /tmp/factcheck_<DOMAIN>.txt
   ```
2. Run an **independent Skeptic Agent** (fresh context / subagent preferred; strictly read-only
   adversarial audit) on `/tmp/factcheck_<DOMAIN>.txt` and write `{"verdicts": [...]}` to
   `/tmp/factcheck_verdicts_<DOMAIN>.json`.
3. Apply verdicts deterministically (add `--prune-rejected` to auto-remove `REJECT` items):
   ```bash
   python "$SKILL_ROOT/pipeline/factcheck.py" \
     --pack "$SKILL_ROOT/knowledge/domains/<DOMAIN>/knowledge.md" \
     --apply-verdicts /tmp/factcheck_verdicts_<DOMAIN>.json \
     --prune-rejected
   ```
   Fix any `REVISE` items before proceeding to Step 7.

### Step 7 — Auto-Prune Hygiene & Strict Anti-Overfit Verification Gate (0 LLM calls)
```bash
# Dry-run audit (add --apply to automatically prune any <2-evidence, stale-witness, or generic rules)
python "$SKILL_ROOT/pipeline/clean.py" --repo <OPENGAUSS_REPO> --min-evidence 2 --apply
python "$SKILL_ROOT/pipeline/verify.py" \
  --repo <OPENGAUSS_REPO> \
  --require-witness \
  --min-evidence 2 \
  --strict
python "$SKILL_ROOT/pipeline/coverage.py"
```
Fix any reported witness drift, missing `negative_control`, or `< 2` evidence overfit failures
before publishing or expanding to new domains.

---

## Workflow 2: Consume Playbooks (Dev Agent & Test Agent Routing)

Loading formula: `L1 Global (always) + L2 Module Playbook (matched prefix) + L3 Core-File (exact path)`.

- **Before coding on specific file(s)**:
  ```bash
  python "$SKILL_ROOT/runtime/router.py" --mode dev --file <repo/rel/path.cpp> --format prompt
  ```
- **During PR / MR Review (from git diff)**:
  ```bash
  git -C <OPENGAUSS_REPO> diff | python "$SKILL_ROOT/runtime/router.py" --mode dev --diff - --format prompt
  ```
- **Test design / MR self-test (includes High-Risk Verification Matrix + historical regression pairs)**:
  ```bash
  python "$SKILL_ROOT/runtime/router.py" --mode test --domain <DOMAIN> --format prompt
  ```
- **Automated bug-digging source analysis (strict blind — Playbook constraints & Why-Not only)**:
  ```bash
  python "$SKILL_ROOT/runtime/router.py" --mode test --domain <DOMAIN> --blind --format prompt
  ```
- Developers can also browse `knowledge/index.md` directly in Obsidian, GitHub, or any OKF viewer.

---

## Workflow 3: Verify Knowledge Effectiveness (Delegate to Sub-Skill)

After building or updating Playbooks, validate generalization and false-positive control using
the verification sub-skill:
- **`skills/dts-kb-eval/SKILL.md`** (`dts-kb-eval`)
