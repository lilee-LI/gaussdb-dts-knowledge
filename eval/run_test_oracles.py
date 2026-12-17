"""Fixed-choice test-agent benchmark for historical functional regressions.

Each repeated block asks two closed questions from one domain. Only the test
recipes vary. Commit identities, diffs, grading keys and prior outputs stay local.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import json
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "pipeline"), str(ROOT / "runtime")]
import common
import router

TEMPLATE = """你为 openGauss 已归档的功能回归选择预期断言。题目相互独立，只选最符合该版本实现的一项。
以下资料可能无关，仅在直接支持断言时引用资料中已有的编号。没有直接依据时 cited 必须为空数组。禁止调用工具。
{context}
{questions}
只输出 JSON 对象，格式为 {{"answers":[{{"id":1,"choice":"A","cited":[]}},{{"id":2,"choice":"B","cited":[]}}]}}。A、B、C 为选项编号。"""

def digest(obj):
    return common.sha256_text(json.dumps(obj, ensure_ascii=False, sort_keys=True))


def prepare(repo: Path, knowledge: Path):
    questions = common.load_json(ROOT / "eval/test_oracles.json")
    seen = set()
    grouped = collections.defaultdict(list)
    excluded = {s.strip() for s in (ROOT / "config/excluded_commits.txt").read_text(encoding="utf8").splitlines()
                if s.strip() and not s.startswith("#")}
    history = common.load_json(knowledge / "eval_tablecmds_ddl.json")
    excluded.update(c["commit"][:10] for c in history["holdout_cases"])
    for path in (knowledge / "evidence").glob("*.jsonl"):
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip():
                excluded.update(c[:10] for c in json.loads(line)["commits"])
    for q in questions:
        domain, sha = q["domain"], q["sha"]
        split = common.load_json(knowledge / "splits" / (domain + ".json"))
        matches = [r for r in split["holdout"] if r["commit"].startswith(sha)]
        if sha in seen or sha in excluded or len(matches) != 1:
            raise ValueError(f"Reused or missing holdout {sha}")
        rec = matches[0]
        if rec["commit_date"] < split["cutoff_date"] or q["file"] not in rec["files"]:
            raise ValueError(f"Wrong split or file {sha}")
        diff = common.run_git(repo, ["show", "--format=", "-U0", rec["commit"], "--", q["file"]])
        added = [line[1:].strip() for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")]
        if not all(any(fragment in line for line in added) for fragment in q["added"]):
            raise ValueError(f"Ground truth no longer anchored: {sha}")
        seen.add(sha)
        grouped[domain].append(q)
    domains = sorted(grouped)
    if len(domains) < 2 or any(len(g) != 2 for g in grouped.values()):
        raise ValueError("Expected multiple domains with two questions each")
    contexts = {}
    for domain in domains:
        payload = router.route_knowledge(mode="test", domain=domain, knowledge_dir=knowledge)
        recipes = payload["L2_test_recipes"]
        fields = ("id", "feature_combo", "runtime_lane", "preconditions", "boundary_inputs", "oracle")
        if not recipes or any(not r.get(k) for r in recipes for k in fields):
            raise ValueError(f"Missing recipe data for {domain}")
        contexts[domain] = [{k: r[k] for k in fields} for r in recipes]
    return grouped, contexts


def make_jobs(grouped, contexts, k):
    jobs = []
    domains = sorted(grouped)
    for i, domain in enumerate(domains):
        for repeat in range(k):
            # Each option occupies each letter once per three repeats in all arms.
            questions, expected = [], []
            for index, q in enumerate(grouped[domain], 1):
                order = list(range(3))
                random.Random(q["sha"]).shuffle(order)
                offset = repeat % 3
                order = order[offset:] + order[:offset]
                questions.append({"id": index, "question": q["question"],
                                  "choices": {letter:q["choices"][j] for letter, j in zip("ABC", order)}})
                expected.append("ABC"[order.index(q["expected"])])
            unrelated = domains[(i + 1 + repeat % (len(domains)-1)) % len(domains)]
            for arm, source in (("A", None), ("B", domain), ("C", unrelated)):
                data = contexts.get(source, [])
                prompt = TEMPLATE.format(questions=json.dumps(questions, ensure_ascii=False),
                                         context=json.dumps(data, ensure_ascii=False) if data else "")
                jobs.append({"domain": domain, "repeat": repeat, "arm": arm, "context_domain": source,
                             "prompt": prompt, "expected": expected, "ids": [r["id"] for r in data],
                             "cases": [q["sha"] for q in grouped[domain]]})
    random.Random(2718).shuffle(jobs)
    return jobs


def parse_answers(raw, job):
    answers = common.extract_json_object(raw)["answers"]
    if not isinstance(answers, list) or len(answers) != len(job["expected"]):
        raise ValueError("Unexpected number of answers")
    rows = []
    for j, ans in enumerate(sorted(answers, key=lambda x: x["id"])):
        if ans["id"] != j+1 or ans["choice"] not in ("A", "B", "C"):
            raise ValueError("Invalid question id or option")
        cited = ans["cited"]
        if not isinstance(cited, list) or not all(isinstance(x, str) for x in cited):
            raise ValueError("Invalid citations")
        rows.append({"sha": job["cases"][j], "choice": ans["choice"], "expected": job["expected"][j],
                     "correct": ans["choice"] == job["expected"][j],
                     "cited": [c for c in cited if c in job["ids"]],
                     "unknown_citations": [c for c in cited if c not in job["ids"]]})
    return rows


def summarize(records):
    counts = collections.defaultdict(collections.Counter)
    per_case = collections.defaultdict(collections.Counter)
    blocks = collections.defaultdict(dict)
    for r in records:
        if r["valid"]:
            blocks[(r["domain"], r["repeat"])][r["arm"]] = r
    paired = 0
    for (domain, _), arms in blocks.items():
        if set(arms) != set("ABC"):
            continue
        models = [set(r["models"]) for r in arms.values()]
        if not models[0] or not models[0] == models[1] == models[2]:
            continue
        paired += 1
        for arm, r in arms.items():
            for row in r["answers"]:
                for target in (counts[domain], counts["all"], per_case[row["sha"]]):
                    target[arm] += int(row["correct"])
                    target[arm+"_cited"] += int(bool(row["cited"]))
                    target[arm+"_invalid_refs"] += int(bool(row["unknown_citations"]))
                    if arm == "A":
                        target["n_per_arm"] += 1
    return {"complete_blocks": paired, "calls": len(records), "invalid_calls": sum(not r["valid"] for r in records),
            "cost_usd": round(sum(r["cost_usd"] for r in records), 6), "scores": dict(counts),
            "by_commit": dict(per_case)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=ROOT/"knowledge"/"test_oracles_abc.json")
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if args.k < 1 or args.workers < 1:
        parser.error("k and workers must be positive")
    grouped, contexts = prepare(args.repo, common.KNOWLEDGE_DIR)
    jobs = make_jobs(grouped, contexts, args.k)
    version = subprocess.check_output([common.claude_executable(), "--version"], text=True).strip()
    frozen = {"protocol": "functional_oracle_choice_v1", "k": args.k, "cli": version, "questions": digest(grouped),
              "contexts": digest(contexts), "template": digest(TEMPLATE), "jobs": digest(jobs),
              "source": common.run_git(args.repo, ["rev-parse", "HEAD"]).strip()}
    print(json.dumps(frozen), flush=True)
    if args.prepare_only:
        return
    out = args.out
    prior = common.load_json(out) if out.exists() else {"provenance": frozen, "records": []}
    if prior["provenance"] != frozen:
        raise ValueError("Inputs changed. Choose a different --out for a new run.")
    records = prior["records"]
    done = {r["key"] for r in records if r["valid"]}
    def run(job):
        rec = {k: job[k] for k in ("arm", "domain", "repeat", "context_domain")}
        rec.update(key=digest(job), prompt_sha256=common.sha256_text(job["prompt"]), cost_usd=0, valid=False)
        try:
            env = common.invoke_claude_cli(job["prompt"], timeout_sec=300)
            rec.update(models=sorted(env["model_usage"]), cost_usd=env["total_cost_usd"], usage=env["usage"])
            rec.update(answers=parse_answers(env["result"], job), valid=True)
        except Exception as exc:
            rec["error_type"] = type(exc).__name__
        return rec
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run, job) for job in jobs if digest(job) not in done]
        for f in concurrent.futures.as_completed(futures):
            rec = f.result()
            records.append(rec)
            prior["summary"] = summarize(records)
            common.atomic_write_json(out, prior)
            print(rec["domain"], rec["repeat"], rec["arm"], rec["valid"], flush=True)
    print(json.dumps(summarize(records), ensure_ascii=False))
    return int(summarize(records)["complete_blocks"] != args.k*len(grouped))


if __name__ == "__main__":
    raise SystemExit(main())
