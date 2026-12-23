"""Regression tests for ticket-first, reviewed, incremental learning."""
from pathlib import Path
import json
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "pipeline"), str(ROOT / "eval")]
import cluster
import common
import coverage
import extract
import incidents
import ingest
import learn
import learning
import mine
import okf
import publication
import run_ab
import verify


class LearningTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo, self.kdir = self.root / "repo", self.root / "knowledge"
        self.repo.mkdir()
        (self.repo / "index.cpp").write_text("void SwapPartitions() {}\n", encoding="utf-8")
        self.data = self.root / "input.jsonl"
        self.work = self.root / "review"
        self.dom = "tablecmds_ddl"

    def ticket(self, n, **fields):
        return {"dts_id": f"INC{n}", "title": "rebuild concurrently",
                "domain": self.dom, "files": ["index.cpp"], "closed_at": "2025-02-20",
                "mechanism": "partition swap", "diff_excerpt": "+ SwapPartitions();", **fields}

    def write(self, tickets):
        self.data.write_text("".join(json.dumps(t) + "\n" for t in tickets), encoding="utf-8")

    def ingest(self, tickets, **opts):
        self.write(tickets)
        return ingest.import_tickets(self.data, self.kdir, **opts)

    def pipeline(self, **opts):
        return learn.run(repo=self.repo, knowledge_dir=self.kdir, **opts)

    def pack(self):
        return self.kdir / "domains" / self.dom / "knowledge.md"

    def answer(self, phase, obj):
        path = next(self.work.rglob(phase + ".json"))
        common.atomic_write_json(path.with_name(phase + ".answer.json"),
                                 dict(fingerprint=common.load_json(path)["fingerprint"], **obj))

    def proposal(self, refs):
        return {"decision": "propose", "items": [
            {"tier": "L2", "title": "Swap protection", "category": "state_and_concurrency",
             "trigger_pattern": "when swapping", "invariant": "protect both sides",
             "dev_check": "check new and old", "negative_control": "skip serial rebuild",
             "paths": ["index.cpp"], "symbols": ["SwapPartitions"], "examples": "two histories",
             "evidence": refs}]}

    def test_import_full_archive_without_git_and_update_in_place(self):
        self.write([self.ticket(i) for i in range(32)])
        first = self.pipeline(tickets=self.data, work_dir=self.work, max_samples=4)
        self.assertEqual(first["mining_summary"]["independent_incidents"], 32)
        self.assertEqual(first["planned_patterns"], 1)
        job = common.load_json(self.kdir / "learning_plan.json")["tasks"][0]
        self.assertEqual(len(job["representative_ids"]), 4)
        prompt = common.load_json(next(self.work.rglob("proposal.json")))["prompt"]
        self.assertEqual(prompt.count('"incident_id":'), 4)
        self.assertIn('"independent_incidents": 32', prompt)
        self.assertEqual(self.pipeline(tickets=self.data)["imported"]["changed_domains"], [])
        self.ingest([self.ticket(0, dev_rca="additional evidence")])
        self.assertEqual(len(incidents.records(self.kdir)), 32)
        self.assertFalse(self.pack().exists())

    def test_status_filter_and_singleton_baseline(self):
        self.ingest([self.ticket(1, status="closed"), self.ticket(2, status="In_Progress"),
                     self.ticket(3, status="无效", dev_rca="invalid case")])
        before = self.pipeline(work_dir=self.work)
        self.assertEqual(before["mining_summary"]["rejected_non_learnable"], 2)
        self.assertEqual(before["planned_patterns"], 0)
        self.assertFalse(self.pipeline(mode="incremental", min_delta=1)["resynthesis_queue"])
        self.ingest([self.ticket(2, status="closed")])
        plan = self.pipeline(mode="incremental", min_delta=5)
        self.assertEqual(plan["planned_patterns"], 1)
        self.assertEqual(self.pipeline(min_evidence=3)["planned_patterns"], 0)
        self.assertEqual(len(incidents.records(self.kdir)), 3)
        with self.assertRaisesRegex(ValueError, "Invalid domain"):
            self.ingest([self.ticket(1, domain="__global__")])

    def test_partial_ticket_update_and_linked_cherry_picks(self):
        def git(repo, args, **kwargs):
            if args[0] == "diff-tree":
                return "index.cpp"
            if args[1] == "-s":
                return args[-1] + " 2025-02-22"
            return "@@ -4,2 +4,2 @@ void SwapPartitions()\n-old();\n+new();"
        with patch.object(common, "run_git", side_effect=git):
            self.ingest([self.ticket(i, mr_commits=[str(i)*40], domains=["threadpool"])
                         for i in (1, 2)], repo=self.repo)
        self.ingest([{"ticket_id": "inc1", "root_cause": "shared RCA"}])
        rows = incidents.records(self.kdir)
        self.assertEqual(len(rows), 4)
        self.assertEqual(len(set(incidents.identities(rows).values())), 1)
        self.assertEqual([r["dev_rca"] for r in rows if r["ticket_id"] == "INC1"], ["shared RCA"]*2)
        self.ingest([{"dts_id": "INC1", "status": "reopened"}])
        self.assertEqual(self.pipeline()["mining_summary"]["rejected_non_learnable"], 2)

    def test_git_import_cannot_leak_reserved_ticket(self):
        sha = "deadbeef1234"
        self.ingest([self.ticket(1, closed_at="2026-02-01", mr_commits=[sha])], cutoff="2026-01-01")
        split = dict(domain=self.dom, train=[{"id":"git-e1", "commit":sha, "files":["index.cpp"]}])
        with patch.object(extract, "extract_diff_and_anchors", return_value=("+abc", [], [])):
            with self.assertRaisesRegex(ValueError, "reserved DTS"):
                extract.extract_records_from_split(repo=self.repo, knowledge_dir=self.kdir, split_data=split)
        self.assertFalse(incidents.records(self.kdir))

    def test_runner_failure_is_local_and_other_tasks_resume(self):
        self.ingest([self.ticket(i, mechanism="first type" if i < 3 else "second type")
                     for i in range(6)])
        good = {"result": json.dumps({"decision": "no_rule", "reason": "incompatible triggers"})}
        responses = [subprocess.TimeoutExpired("runner", 1),
                     {"result": json.dumps({"decision": "propose", "items": [None]})}, good]
        with patch.object(common, "invoke_llm", side_effect=responses):
            out = self.pipeline(execute=True, limit=3)
        self.assertEqual(len(out["failures"]), 2)
        self.assertEqual(len(out["completed"]), 1)
        self.assertEqual(self.pipeline()["planned_patterns"], 2)
        self.assertFalse(self.pack().exists())

    def test_holdout_follows_duplicate_and_multiple_mrs(self):
        base = self.ticket(1, mr_commits=["deadbeef1234", "baadf00d1234"])
        future = self.ticket(2, duplicate_of="INC1", closed_at="2026-05-01")
        result = self.ingest([base, future, self.ticket(3)], cutoff="2026-01-01")
        self.assertEqual(result["held_incidents"], 1)
        self.assertEqual([r["ticket_id"] for r in incidents.records(self.kdir)], ["INC3"])
        self.assertEqual(self.ingest([self.ticket(4, mr_commits=["deadbeef"])])["held_incidents"], 1)
        with self.assertRaisesRegex(ValueError, "spans"):
            self.ingest([self.ticket(5, duplicate_of="INC3", closed_at="2026-07-09")], cutoff="2026-01-01")
        self.assertEqual(len(incidents.records(self.kdir)), 1)

    def test_five_reworks_never_vote_five_times(self):
        p = self.kdir / "evidence" / "threadpool.jsonl"
        rows = [dict(id="e"+str(n), domain="threadpool", ticket_id="one",
                     commits=[f"abcdef000{n}"], title="fix knl_session_init",
                     files=["p.cpp", "b.cpp"]) for n in range(5)]
        common.atomic_write_text(p, "\n".join(map(json.dumps, rows)))
        result = self.pipeline(mode="incremental")
        self.assertEqual(result["resynthesis_queue"], [])
        self.assertEqual(result["planned_patterns"], 0)
        self.assertEqual(result["mining_summary"]["independent_incidents"], 1)
        self.assertEqual(result["mining_summary"]["co_change_coupling_pairs"], 0)
        okf.write_okf_pack(self.kdir / "domains/threadpool/knowledge.md",
                            {"tier": "L2_domain", "domain": "threadpool",
                             "exclusions": [dict(title="T", id="X", rationale="intentional", evidence=["e0", "e4"])]})
        rep = verify.verify_knowledge(repo=self.repo, knowledge_dir=self.kdir, min_evidence=2)
        self.assertEqual(rep["status"], "FAIL")
        self.assertIn("overfit", str(rep["failures"]))

    def test_transitive_aliases_and_independent_cross_domain_support(self):
        rows = [{"id": "1", "ticket_id": "A", "commits": ["abc1234"]},
                {"id": "2", "ticket_id": "B", "commits": ["abc1234eeee"]},
                {"id": "3", "duplicate_of": "B", "ticket_id": "C"}]
        self.assertEqual(len(set(incidents.identities(rows).values())), 1)
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            incidents.identities(rows + [{"id": "4", "commits": ["abc1234fff"]}])
        self.ingest([self.ticket(1, domains=["threadpool"]), self.ticket(2, domains=["threadpool"])])
        doc, _ = cluster.build_clusters(knowledge_dir=self.kdir)
        self.assertFalse(doc["promoted_L1"])
        self.assertEqual(doc["summary"]["independent_incidents"], 2)

    def test_unknown_family_and_no_empty_classifier_fallback(self):
        self.ingest([self.ticket(1, mechanism="", diff_excerpt="+ ShareUpdateExclusiveLock;"),
                     self.ticket(2, mechanism="", diff_excerpt="- ShareUpdateExclusiveLock;"),
                     self.ticket(3, mechanism="", title="isolated new issue", diff_excerpt="+ bizarre();"),
                     self.ticket(4, title="fix code style typo", mechanism="")])
        doc, pending = cluster.build_clusters(knowledge_dir=self.kdir)
        self.assertEqual(doc["summary"]["rejected_non_reusable"], 1)
        self.assertEqual(len(pending["unmatched_ids"]), 1)
        groups = doc["qualified_L2"][self.dom]
        self.assertTrue(any("shareupdateexclusivelock" in g["name"] for g in groups))

    def test_incident_profile_keeps_explicit_rca_and_gaps_separate(self):
        self.ingest([self.ticket(i, dev_rca="wrong lock mode", test_gap="concurrent insert",
                                 domains=["threadpool"]) for i in (1, 2)] +
                    [self.ticket(3, duplicate_of="INC1", dev_rca="wrong lock mode", test_gap="concurrent insert"),
                     self.ticket(4)])
        report = mine.mine_statistics(knowledge_dir=self.kdir)
        profile = report["ticket_profile"]
        self.assertEqual(profile["with_field"]["dev_rca"], 2)
        self.assertEqual(profile["with_field"]["repro"], 0)
        self.assertEqual(profile["repeated_values"]["test_gap"], [{"value":"concurrent insert","incidents":2}])
        self.assertIn("wrong lock mode", mine.render_mining_report_md(report))

    def test_scoped_counts_and_path_only_signals(self):
        self.ingest([self.ticket(i, domain="threadpool", title="DMS failure",
                                 files=["x/knl_session.cpp", "y.cpp"]) for i in range(3)]
                    + [self.ticket(9, files=["x/knl_session.cpp"])])
        rep = mine.mine_statistics(knowledge_dir=self.kdir)
        self.assertFalse(rep["per_domain_couplings"][self.dom])
        self.assertEqual(rep["per_domain_couplings"]["threadpool"][0]["support"], 3)
        self.assertFalse(any("runtime:threadpool" in (pair["feature_a"], pair["feature_b"])
                             for pair in rep["feature_matrix"]))
        self.assertEqual(rep["path_only_signals"]["runtime:threadpool"], 4)

    def test_reviewed_roundtrip_incremental_idempotence_and_no_loss(self):
        self.ingest([self.ticket(i) for i in range(5)])
        self.pipeline(work_dir=self.work)
        refs = common.load_json(self.kdir / "learning_plan.json")["tasks"][0]["representative_ids"][:2]
        self.answer("proposal", self.proposal(refs))
        report = self.pipeline(work_dir=self.work)
        self.assertEqual(report["waiting"][0][1], "review")
        self.assertFalse(self.pack().exists())
        uid = "DOM-" + incidents.digest([report["waiting"][0][0], "L2", "Swap protection"])[:14]
        verdict = {"id": uid, "supported_evidence": refs, "verdict": "PASS", "reason": "both verified"}
        self.answer("review", {"verdicts": [verdict]})
        result = self.pipeline(work_dir=self.work)
        self.assertEqual(result["published"], [uid])
        totals = coverage.build_coverage(knowledge_dir=self.kdir)["totals"]
        self.assertEqual(totals["cited_independent_incidents"], 2)
        self.assertEqual(totals["fully_processed_records"], 5)
        old = self.pack().read_bytes()
        state = (self.kdir / "learning_state.json").read_bytes()
        self.assertEqual(self.pipeline(mode="incremental")["planned_patterns"], 0)
        self.assertEqual(self.pipeline()["planned_patterns"], 0)
        self.assertFalse(coverage.build_coverage(knowledge_dir=self.kdir)["resynthesis_needed"])
        self.ingest([self.ticket(6)])
        self.assertEqual(self.pipeline(mode="incremental")["planned_patterns"], 0)
        with patch.object(common, "invoke_llm", return_value={"result": "{}"}) as llm:
            failed = self.pipeline(mode="incremental", min_delta=1, execute=True)
            self.assertIn("Missing proposal", failed["failures"][0]["reason"])
            self.assertIn("protect both sides", llm.call_args.args[0])
            self.assertIn("INC6", llm.call_args.args[0])
        self.assertEqual(self.pack().read_bytes(), old)
        self.assertEqual((self.kdir / "learning_state.json").read_bytes(), state)
        self.assertEqual(self.pipeline(mode="incremental", min_delta=1)["planned_patterns"], 1)

    def test_partial_baseline_backlog_does_not_trigger_weekly(self):
        self.ingest([self.ticket(n, mechanism="first type" if n < 6 else "second type")
                     for n in range(12)])
        with patch.object(common, "invoke_llm", return_value={"result": json.dumps(
                {"decision": "no_rule", "reason": "different contracts"})}):
            report = self.pipeline(limit=1, execute=True)
        self.assertGreater(report["pending_patterns"], 0)
        backlog = (self.kdir / "learning_plan.json").read_bytes()
        weekly = self.pipeline(mode="incremental", min_delta=1)
        self.assertEqual(weekly["planned_patterns"], 0)
        self.assertEqual(weekly["resynthesis_queue"], [])
        self.assertEqual((self.kdir / "learning_plan.json").read_bytes(), backlog)
        self.assertEqual(self.pipeline()["planned_patterns"], report["pending_patterns"])
        self.ingest([self.ticket(20, mechanism="second type")])
        self.assertGreater(self.pipeline(mode="incremental", min_delta=1)["planned_patterns"], 0)

    def test_review_must_cover_each_source(self):
        changes = [("items", {"id": "x", "evidence": ["a", "b"]})]
        for vs in [[], [dict(id="x", verdict="PASS", reason="ok", supported_evidence=["a"])],
                   [dict(id="x", verdict="REVISE", reason="not supported", supported_evidence=["a", "b"])]]:
            with self.assertRaises(ValueError):
                learning.check_verdicts(changes, {"verdicts": vs})

    def test_no_rule_acknowledges_work_not_publication_and_rca_change_reopens(self):
        self.ingest([self.ticket(1), self.ticket(2)])
        with patch.object(common, "invoke_llm", return_value={"result": json.dumps(
                {"decision": "no_rule", "reason": "different contracts"})}):
            self.assertEqual(self.pipeline(execute=True)["pending_patterns"], 0)
        self.assertFalse(self.pack().exists())
        self.assertEqual(self.pipeline(mode="incremental", min_delta=1)["planned_patterns"], 0)
        self.ingest([self.ticket(1, dev_rca="new RCA")])
        self.assertGreater(self.pipeline(mode="incremental", min_delta=1)["planned_patterns"], 0)

    def test_invalid_staging_and_write_failure_restore_published_bytes(self):
        self.kdir.mkdir()
        root = self.kdir / "index.md"
        root.write_bytes(b"old")
        with self.assertRaisesRegex(ValueError, "Publication rejected"):
            with publication.transaction(self.kdir, self.repo) as stage:
                common.atomic_write_json(stage / "domains/d/knowledge.json",
                                         {"items": [{"id": "bad", "evidence": ["invented"]}]})
        self.assertEqual(root.read_bytes(), b"old")
        stage = self.root / "manual"
        stage.mkdir()
        (stage / "index.md").write_text("new")
        (stage / "learning_state.json").write_text("{}")
        replace = Path.replace
        def fail_one(path, dest):
            if path.name == "learning_state.json":
                raise OSError("test failure")
            return replace(path, dest)
        with patch.object(Path, "replace", fail_one), self.assertRaises(OSError):
            publication._commit(stage, self.kdir)
        self.assertEqual(root.read_bytes(), b"old")

    def test_location_without_cause_cannot_win_even_with_valid_citation(self):
        f = {"function": "reindex", "line_range": "1-2", "root_cause": "cache missing",
             "cited_knowledge_ids": ["DOM1"]}
        miss = {"parse_ok": True, "hit_gt": False}
        case = {"commit": "aabbccdde1", "file": "a.cpp", "valid_knowledge_ids": ["DOM1"],
                "arm_A": [dict(miss)], "arm_B": [dict(miss, hit_gt=True, site_findings=[f],
                 cited_knowledge_ids=["DOM1"])], "arm_C": [dict(miss)]}
        key = next(iter(run_ab.score_causes([case])))
        run_ab.score_causes([case], {key: {"correct": False, "reason": "fix is the status value"}})
        totals = run_ab._summarize_totals([case], [{"paired_parse_ok": True}])
        self.assertEqual(totals["paired_B_hits"], 1)
        self.assertEqual(totals["cause_B_hits"], 0)
        self.assertEqual(run_ab.evaluate_acceptance_gate(totals)["verdict"], "NO-GO")
        case["arm_C"] = []
        self.assertEqual(run_ab._summarize_totals([case], [])["paired_valid_trials"], 0)


if __name__ == "__main__":
    unittest.main()
