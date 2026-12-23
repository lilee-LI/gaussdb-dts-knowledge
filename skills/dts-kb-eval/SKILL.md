---
name: dts-kb-eval
description: >
  Agent-agnostic knowledge effectiveness verification sub-skill for `gaussdb-dts-knowledge`.
  Enforces the pre-eval anti-overfitting gate (`verify --require-witness --min-evidence 2 --strict`),
  runs leak-free holdout auditing, and supports both (A) Sibling Generalization testing
  (early DTS -> unseen later sibling bugs in different functions) and (B) paired blind A/B/C
  + post-fix negative control evaluation using the host agent or isolated subagents (no Claude CLI required).
---

# DTS Knowledge Verification Sub-Skill (`dts-kb-eval`)

Use this sub-skill after distilling or updating OKF Playbooks to objectively verify that the
knowledge is **non-overfitting, genuinely reusable, and does not increase false positives**.

**Agent-Agnostic Protocol**:
No external vendor CLI (`claude`, etc.) is required. Python scripts enforce structural gates,
prepare blind tasks, and score multi-hunk ground truth deterministically; **the host Agent
(preferring isolated, fresh-context subagents per task)** executes the blind reviews.

Let `SKILL_ROOT` be the root directory of `gaussdb-dts-knowledge` (`../..` from this file).

---

## Step 0: Pre-Eval Structural & Anti-Overfit Gate (0 LLM calls)

Before spending any review tokens, confirm the Playbook itself has zero witness drift and zero
single-commit overfit entries:
```bash
python "$SKILL_ROOT/pipeline/verify.py" \
  --repo <OPENGAUSS_REPO> \
  --require-witness \
  --min-evidence 2 \
  --strict
```
If this fails, return to `SKILL.md` Workflow 1 and fix the Playbook first.

---

## Step 1: Audit Holdouts for Zero Leakage (0 LLM calls)

Ensure holdouts do not overlap with training evidence, cross-domain training commits, or prior runs:
```bash
python "$SKILL_ROOT/eval/audit_holdouts.py"
```
Confirm `overlap_with_train_or_previous` is `[]` in `knowledge/audited_splits/audit.json`.

---

## Step 2: Choose Verification Mode

### Mode A — Blind A/B/C + Post-Fix Negative Control on Audited Holdouts (Recommended, Agent-Native)
1. **Prepare blind tasks (0 LLM calls)**:
   ```bash
   python "$SKILL_ROOT/eval/run_ab.py" \
     --prepare-tasks /tmp/eval_tasks_<DOMAIN>.json \
     --gt-out /tmp/eval_gt_<DOMAIN>.json \
     --split "$SKILL_ROOT/knowledge/audited_splits/<DOMAIN>.json" \
     --repo <OPENGAUSS_REPO> \
     --k 2 \
     --max-cases 5 \
     --max-negatives 3
   ```
   **STRICT BLINDNESS RULE**: NEVER read `/tmp/eval_gt_<DOMAIN>.json`, `git log`, or `git show`
   for the holdout commits while executing blind reviews.
2. **Execute blind reviews as Host Agent / Isolated Subagents**:
   Read `/tmp/eval_tasks_<DOMAIN>.json`. Execute each `task_id` independently (preferring fresh
   isolated subagents so Arm B cannot leak into Arm A/C), outputting `{"findings": [...]}` per
   task into `/tmp/eval_responses_<DOMAIN>.json`:
   ```json
   {
     "agent": "<host-agent-and-model-name>",
     "responses": {
       "case_01_A_t1": { "findings": [] },
       "case_01_B_t1": { "findings": [ ... ] }
     }
   }
   ```
3. **Deterministic scoring & GO / NO-GO gate (0 LLM calls)**:
   ```bash
   python "$SKILL_ROOT/eval/run_ab.py" \
     --score-responses /tmp/eval_responses_<DOMAIN>.json \
     --gt /tmp/eval_gt_<DOMAIN>.json \
     --out "$SKILL_ROOT/knowledge/eval_audited_<DOMAIN>.json"
   ```

### Mode B — Sibling Generalization Test (Partial-DTS → Unseen Sibling Bug in Different Functions)
Use when validating whether patterns in `knowledge/clusters.json` generalize across functions
rather than memorizing historical patches (supports any pluggable `--runner "<cmd>"`):
```bash
python "$SKILL_ROOT/eval/run_generalization.py" \
  --repo <OPENGAUSS_REPO> \
  --pattern <PATTERN_KEY> \
  --k 2 --train-size 3 --test-size 2 \
  --runner "<your-llm-cli-cmd>" \
  --out "$SKILL_ROOT/knowledge/eval_sibling_<PATTERN_KEY>.json"
```

---

## Step 3: Acceptance Gate (`GO` requires all 4)

1. `B_beats_A_and_C_hits`: `B_hits > max(A_hits, C_hits)`
2. `B_beats_C_cases`: `B_gt_C_cases > C_gt_B_cases` (Playbook outperforms unrelated placebo)
3. `B_has_verified_citations`: `B_cited_trials > 0` (fabricated IDs are stripped automatically)
4. `B_no_extra_negative_fp`: `neg_B_total_findings <= neg_A_total_findings` (no FP regression)

---

## Step 4: Report Verdict & Actionable Diagnosis

Report a concise table (`A / B / C` hits, verified citations, post-fix negative findings `A vs B`,
and `GO / NO-GO` verdict). If `NO-GO`, diagnose specifically whether the gap is:
- **Overfitting** (too tied to 1 function) → widen `trigger_pattern` and enforce `--min-evidence 2`;
- **Underfitting** (too abstract / platitude) → sharpen concrete catalog/cache/storage/lock checklists;
- **Negative FP** → tighten `negative_control` or add an intentional `Why-Not` exclusion.
