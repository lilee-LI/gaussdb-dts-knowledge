"""Closed, offline regression tests for the test-agent experiment."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
import run_test_oracles as oracle


class TestOracleProtocol(unittest.TestCase):
    def setUp(self):
        self.groups = {d: [{"sha": f"hidden-{d}-{n}", "expected": n, "question": "Q?",
                            "choices": ["alpha", "beta", "gamma"], "added": ["PRIVATE DIFF"]} for n in range(2)]
                       for d in ("one", "two", "three")}
        self.jobs = oracle.make_jobs(self.groups, {d: [{"id": d}] for d in self.groups}, k=3)

    def test_no_answer_or_evidence_leak_and_balanced_letter_order(self):
        self.assertEqual(len(self.jobs), 27)
        for d in self.groups:
            for arm in "ABC":
                group = [j for j in self.jobs if j["domain"] == d and j["arm"] == arm]
                self.assertEqual(len(group), 3)
                self.assertEqual({j["expected"][0] for j in group}, set("ABC"))
            for repeat in range(3):
                triplet = [j for j in self.jobs if j["domain"] == d and j["repeat"] == repeat]
                self.assertEqual(len({tuple(j["expected"]) for j in triplet}), 1)
                self.assertEqual(len({j["prompt"].split('"question":', 1)[1] for j in triplet}), 1)
                for j in triplet:
                    self.assertNotIn("hidden-", j["prompt"])
                    self.assertNotIn("PRIVATE DIFF", j["prompt"])
                    self.assertNotIn("expected", j["prompt"])
                    if j["arm"] == "C":
                        self.assertNotEqual(j["context_domain"], d)

    def test_fabricated_citations_do_not_count_and_missing_answers_are_not_misses(self):
        job = next(j for j in self.jobs if j["arm"] == "B")
        valid = [{"id": i + 1, "choice": opt, "cited": ["fake"]} for i, opt in enumerate(job["expected"])]
        rows = oracle.parse_answers(json.dumps({"answers": valid}), job)
        self.assertTrue(all(r["correct"] for r in rows))
        self.assertFalse(any(r["cited"] for r in rows))
        self.assertEqual(rows[0]["unknown_citations"], ["fake"])
        with self.assertRaises(ValueError):
            oracle.parse_answers(json.dumps({"answers": valid[:1]}), job)

    def test_incomplete_and_mixed_model_triplets_excluded(self):
        records = [{"arm": a, "domain": "one", "repeat": 1, "models": ["m"], "cost_usd": 1,
                    "valid": True, "answers": [{"sha": "s", "correct": True, "cited": [], "unknown_citations": []}]}
                   for a in "ABC"]
        self.assertEqual(oracle.summarize(records)["scores"]["all"]["n_per_arm"], 1)
        self.assertEqual(oracle.summarize(records[:2])["complete_blocks"], 0)
        records[0]["models"] = ["m2"]
        self.assertEqual(oracle.summarize(records)["complete_blocks"], 0)
        records[0]["valid"] = False
        self.assertEqual(oracle.summarize(records)["invalid_calls"], 1)
        self.assertEqual(oracle.summarize(records)["cost_usd"], 3)
