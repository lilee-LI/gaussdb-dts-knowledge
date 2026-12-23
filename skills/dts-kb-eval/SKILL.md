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
If this fails, return to the historical learning workflow and fix the Playbook first.

---

## Step 1: Audit Holdouts for Zero Leakage (0 LLM calls)

Ensure holdouts do not overlap with training evidence, cross-domain training commits, or prior runs:
```bash
python "$SKILL_ROOT/eval/audit_holdouts.py" --previous <PRIOR_REPORT.json>
```
Repeat `--previous` per earlier run, or omit it when there is none. This command audits Git splits in `splits/*.json`. Text-only reservations in `holdout/tickets.jsonl` require separately prepared reference judgments and cannot be scored as patch locations.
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

## Step 3. Review root causes blind to the arm

The first report contains a `review_queue` of location-matched findings. Give only the queue and the reference changes to an independent reviewer. Compare each claimed cause, affected operation and failure direction to the actual fix. Keep the original finding hashes. Each hash binds the commit, file, line range, function and exact cause. A correct location alone is insufficient.

Save a JSON object as `adjudications.json`. Include a Boolean and a specific reason for each queued claim.

```json
{"<hash from review_queue>":{"correct":true,"reason":"Explain the causal match to the reference fix."}}
```

```bash
python "$SKILL_ROOT/eval/run_ab.py" \
  --repo <OPENGAUSS_REPO> \
  --rescore <INITIAL_REPORT.json> \
  --adjudications adjudications.json \
  --out reviewed_report.json
```

The blind scoring command also accepts `--adjudications`. Keep the original report. A historical report missing valid citation data or negative pair status needs a fresh evaluation.

## Step 4. Report eligibility and effect

Report paired trial counts, parse errors, location hits and independently accepted cause hits for A, B and C. Include the number of unique B wins with a verified citation on the correct finding, unresolved judgments, and negative controls. GO requires all of the following.

- At least one valid A/B/C triple. B leads A and C on paired location hits and beats C on more cases than it loses.
- All paired site claims are adjudicated. B leads both controls on verified causes and has a unique cause win citing a routed knowledge ID.
- The post-fix negative set is nonempty and completely paired. B increases neither total findings nor false positives at the fixed site compared with A.

For NO-GO, separate missing judgments and invalid trials from incorrect causes, weak retrieval, overfitting and negative-control regressions. Report the actual sample size and any reuse of prior evaluation cases.
