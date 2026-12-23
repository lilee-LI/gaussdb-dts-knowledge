"""Reproducible offline history + weekly self-check. No model or production data."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import common
import learn


def run_benchmark(count=20_000):
    if count < 80:
        raise ValueError("At least two examples per synthetic mechanism are required")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        kb, export = root / "kb", root / "history.jsonl"

        def ticket(i):
            return {"dts_id": f"SIM-{i}", "status": "closed", "domain": "tablecmds_ddl",
                    "closed_at": "2025-06-12", "version": f"V{i % 3}",
                    "title": "rebuild partition concurrently", "mechanism": f"simulated contract {i % 40}",
                    "dev_rca": f"synthetic swap case {i % 40}", "files": ["index.cpp", "tablecmds.cpp"],
                    "functions": ["SwapPartitions"], "diff_excerpt": "+ SwapPartitions();"}

        def run(**opts):
            return learn.run(repo=root, knowledge_dir=kb, max_samples=8, **opts)

        with export.open("w", encoding="utf-8") as out:
            for i in range(count):
                out.write(json.dumps(ticket(i)) + "\n")
        start = time.monotonic()
        report = run(tickets=export, cutoff_date="2026-01-01", work_dir=root / "review", limit=2)
        elapsed = time.monotonic() - start
        assert report["mining_summary"]["independent_incidents"] == count
        tasks = common.load_json(kb / "learning_plan.json")["tasks"]
        assert len(tasks) >= 40 and len(report["waiting"]) == 2
        assert all(2 <= len(t["representative_ids"]) <= 8 for t in tasks)
        # Verify checkpoint behavior without creating knowledge from synthetic data.
        answer = {"result": json.dumps({"decision": "no_rule", "reason": "simulation only"})}
        with patch.object(common, "invoke_llm", return_value=answer) as fake:
            base = run(execute=True)
            assert not base["failures"] and base["pending_patterns"] == 0
            assert fake.call_count == len(tasks)
            noop = run(mode="incremental", execute=True)
            assert noop["planned_patterns"] == 0 and fake.call_count == len(tasks)
            export.write_text(json.dumps(ticket(count)) + "\n", encoding="utf-8")
            delta = run(mode="incremental", tickets=export, min_delta=1)
            assert 0 < delta["planned_patterns"] < len(tasks)
        return {"synthetic_tickets": count, "historical_tasks": len(tasks),
                "max_sample_size": max(len(t["representative_ids"]) for t in tasks),
                "import_and_plan_seconds": round(elapsed, 2),
                "unchanged_weekly_tasks": noop["planned_patterns"],
                "one_new_ticket_tasks": delta["planned_patterns"], "external_model_calls": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=20_000)
    print(json.dumps(run_benchmark(parser.parse_args().count), indent=2))
