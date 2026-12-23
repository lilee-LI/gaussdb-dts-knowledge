#!/usr/bin/env python3
"""Unit tests for L3 multi-domain lifecycle, batched synthesis, coverage delta, strict verify, and diff/blind routing."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "runtime"))
sys.path.insert(0, str(ROOT / "eval"))

import clean  # noqa: E402
import cluster  # noqa: E402
import common  # noqa: E402
import coverage  # noqa: E402
import factcheck  # noqa: E402
import mine  # noqa: E402
import okf  # noqa: E402
import router  # noqa: E402
import run_ab  # noqa: E402
import run_generalization  # noqa: E402
import synthesize  # noqa: E402
import verify  # noqa: E402
import weekly_sync  # noqa: E402


def _make_mini_repo(root: Path) -> Path:
    repo = root / "repo"
    (repo / "src" / "common" / "backend" / "utils" / "misc").mkdir(parents=True, exist_ok=True)
    (repo / "src" / "gausskernel" / "optimizer" / "commands").mkdir(parents=True, exist_ok=True)
    (repo / "src" / "common" / "backend" / "utils" / "misc" / "guc.cpp").write_text(
        "void InitializeOneGUCOption() {\n    int x = 1;\n}\n"
        "void AssignSharedGuc() {\n    int y = 2;\n}\n",
        encoding="utf-8",
    )
    (repo / "src" / "gausskernel" / "optimizer" / "commands" / "tablecmds.cpp").write_text(
        "void ATExecAlterColumnType() {\n    return;\n}\n",
        encoding="utf-8",
    )
    return repo


def _write_evidence(kdir: Path, domain: str, ids: list[str]) -> None:
    p = kdir / "evidence" / f"{domain}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        {
            "id": eid,
            "domain": domain,
            "commits": [f"{idx:010x}"],
            "full_commit": f"{idx:040x}",
            "commit_date": "2025-10-01",
            "source_quality": "commit_only",
            "title": f"fix {eid}",
            "files": ["src/common/backend/utils/misc/guc.cpp"],
            "functions": ["InitializeOneGUCOption"],
            "symbols": ["InitializeOneGUCOption"],
            "diff_excerpt": "+ return;",
        }
        for idx, eid in enumerate(ids, start=1)
    ]
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


class RefinementTests(unittest.TestCase):
    def test_l3_shared_file_merge_and_stale_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _make_mini_repo(root)
            kdir = root / "knowledge"
            _write_evidence(kdir, "threadpool", ["DTS-THREADPOOL-1"])
            _write_evidence(kdir, "tablecmds_ddl", ["DTS-TABLECMDS_DDL-1"])

            guc_path = "src/common/backend/utils/misc/guc.cpp"
            tbl_path = "src/gausskernel/optimizer/commands/tablecmds.cpp"

            # 1. threadpool writes L3 on guc.cpp
            synthesize.persist_synthesized_pack(
                domain="threadpool",
                synthesized={
                    "L1_global": [],
                    "L2_domain": [],
                    "L3_files": [{
                        "id": "FIL-THRE-001",
                        "file": guc_path,
                        "title": "Threadpool GUC guard",
                        "paths": [guc_path],
                        "symbols": ["InitializeOneGUCOption"],
                        "invariant": "Guard g_instance writes",
                        "negative_control": "Postmaster startup is fine",
                        "evidence": ["DTS-THREADPOOL-1"],
                    }],
                    "test_recipes": [],
                    "exclusions": [],
                },
                repo=repo,
                knowledge_dir=kdir,
                evidence_ids=["DTS-THREADPOOL-1"],
            )

            # 2. tablecmds_ddl ALSO writes L3 on guc.cpp + tablecmds.cpp (must NOT overwrite threadpool!)
            synthesize.persist_synthesized_pack(
                domain="tablecmds_ddl",
                synthesized={
                    "L1_global": [],
                    "L2_domain": [],
                    "L3_files": [
                        {
                            "id": "FIL-TABL-001",
                            "file": guc_path,
                            "title": "DDL GUC guard",
                            "paths": [guc_path],
                            "symbols": ["AssignSharedGuc"],
                            "invariant": "Keep DDL GUC consistent",
                            "negative_control": "Read-only query is fine",
                            "evidence": ["DTS-TABLECMDS_DDL-1"],
                        },
                        {
                            "id": "FIL-TABL-002",
                            "file": tbl_path,
                            "title": "Tablecmds guard",
                            "paths": [tbl_path],
                            "symbols": ["ATExecAlterColumnType"],
                            "invariant": "Check phase ordering",
                            "negative_control": "Temp table is fine",
                            "evidence": ["DTS-TABLECMDS_DDL-1"],
                        },
                    ],
                    "test_recipes": [],
                    "exclusions": [],
                },
                repo=repo,
                knowledge_dir=kdir,
                evidence_ids=["DTS-TABLECMDS_DDL-1"],
            )

            slug_guc = common.safe_file_slug(guc_path)
            guc_doc = okf.load_knowledge_pack(kdir / "files" / f"{slug_guc}.md")
            self.assertEqual([it["id"] for it in guc_doc["items"]], ["FIL-THRE-001", "FIL-TABL-001"])
            self.assertEqual(guc_doc["domains"], ["threadpool", "tablecmds_ddl"])
            self.assertEqual(guc_doc["type"], "FileKnowledge")
            self.assertTrue((kdir / "index.md").is_file())
            self.assertIn('okf_version: "0.1"', (kdir / "index.md").read_text(encoding="utf-8"))

            # Verify and coverage both handle multi-domain L3 cleanly
            vrep = verify.verify_knowledge(repo=repo, knowledge_dir=kdir, require_witness=True)
            self.assertEqual(vrep["status"], "PASS", vrep)
            cov = coverage.build_coverage(knowledge_dir=kdir)
            self.assertEqual(cov["domains"]["threadpool"]["L3_file_items"], 1)
            self.assertEqual(cov["domains"]["tablecmds_ddl"]["L3_file_items"], 2)

            # 3. Re-synthesize tablecmds_ddl with NO L3 items -> tablecmds.cpp removed, guc.cpp keeps threadpool item
            rep = synthesize.persist_synthesized_pack(
                domain="tablecmds_ddl",
                synthesized={"L1_global": [], "L2_domain": [], "L3_files": [], "test_recipes": [], "exclusions": []},
                repo=repo,
                knowledge_dir=kdir,
                evidence_ids=["DTS-TABLECMDS_DDL-1"],
            )
            self.assertEqual(rep["L3_files_removed"], [tbl_path])
            self.assertFalse((kdir / "files" / f"{common.safe_file_slug(tbl_path)}.json").exists())
            self.assertFalse((kdir / "files" / f"{common.safe_file_slug(tbl_path)}.md").exists())
            guc_doc_after = okf.load_knowledge_pack(kdir / "files" / f"{slug_guc}.md")
            self.assertEqual([it["id"] for it in guc_doc_after["items"]], ["FIL-THRE-001"])

    def test_verify_strict_fails_on_advisory(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _make_mini_repo(root)
            kdir = root / "knowledge"
            _write_evidence(kdir, "threadpool", ["DTS-THREADPOOL-1"])
            guc_path = "src/common/backend/utils/misc/guc.cpp"
            synthesize.persist_synthesized_pack(
                domain="threadpool",
                synthesized={
                    "L1_global": [],
                    "L2_domain": [{
                        "id": "DOM-THRE-001",
                        "title": "Missing negative control",
                        "paths": [guc_path],
                        "symbols": ["InitializeOneGUCOption"],
                        "invariant": "Some invariant",
                        "evidence": ["DTS-THREADPOOL-1"],
                    }],
                    "L3_files": [],
                    "test_recipes": [],
                    "exclusions": [],
                },
                repo=repo,
                knowledge_dir=kdir,
                evidence_ids=["DTS-THREADPOOL-1"],
            )
            rc_normal = verify.main(["--repo", str(repo), "--knowledge-dir", str(kdir), "--require-witness"])
            rc_strict = verify.main(["--repo", str(repo), "--knowledge-dir", str(kdir), "--require-witness", "--strict"])
            self.assertEqual(rc_normal, 0)
            self.assertEqual(rc_strict, 1)

    def test_coverage_tracks_unsynthesized_evidence_delta(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _make_mini_repo(root)
            kdir = root / "knowledge"
            all_ids = [f"DTS-THREADPOOL-{i}" for i in range(1, 8)]
            _write_evidence(kdir, "threadpool", all_ids)
            synthesize.persist_synthesized_pack(
                domain="threadpool",
                synthesized={"L1_global": [], "L2_domain": [], "L3_files": [], "test_recipes": [], "exclusions": []},
                repo=repo,
                knowledge_dir=kdir,
                evidence_ids=all_ids[:2],
            )
            cov = coverage.build_coverage(knowledge_dir=kdir)
            dom = cov["domains"]["threadpool"]
            self.assertEqual(dom["evidence_records"], 7)
            self.assertEqual(dom["synthesized_evidence_records"], 2)
            self.assertEqual(dom["unsynthesized_evidence_records"], 5)
            self.assertTrue(dom["needs_resynthesis"])
            self.assertIn("threadpool", cov["resynthesis_needed"])

    def test_ticket_grouping_and_batched_synthesis(self) -> None:
        records = [
            {
                "id": "DTS-TABLECMDS_DDL-1",
                "ticket_id": "DTS20250001",
                "source_quality": "ticket_enriched",
                "symptom": "crash on alter",
                "commit_date": "2025-09-01",
                "title": "first attempt",
                "files": ["src/gausskernel/optimizer/commands/tablecmds.cpp"],
                "functions": ["ATExecAlterColumnType"],
                "diff_excerpt": "+ fix1;",
            },
            {
                "id": "DTS-TABLECMDS_DDL-2",
                "ticket_id": "DTS20250001",
                "source_quality": "ticket_enriched",
                "symptom": "crash on alter",
                "commit_date": "2025-09-02",
                "title": "rework fix",
                "files": ["src/gausskernel/optimizer/commands/tablecmds.cpp"],
                "functions": ["ATExecAlterColumnType"],
                "diff_excerpt": "+ fix2;",
            },
        ]
        formatted = synthesize.format_evidence_for_synthesis(records)
        self.assertIn("MULTI-MR TICKET GROUP [DTS20250001] (2 rework commits", formatted)
        self.assertIn("DTS-TABLECMDS_DDL-1", formatted)
        self.assertIn("DTS-TABLECMDS_DDL-2", formatted)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _make_mini_repo(root)
            kdir = root / "knowledge"
            _write_evidence(kdir, "threadpool", [f"DTS-THREADPOOL-{i}" for i in range(1, 6)])

            calls: list[str] = []
            def _fake_cli(prompt: str, **kwargs):
                calls.append(prompt)
                return {
                    "result": json.dumps({
                        "L1_global": [],
                        "L2_domain": [],
                        "L3_files": [],
                        "test_recipes": [],
                        "exclusions": [],
                    }),
                    "usage": {},
                    "total_cost_usd": 0.01,
                    "duration_ms": 100,
                    "model_usage": {},
                    "session_id": "test",
                }

            with mock.patch.object(common, "invoke_claude_cli", side_effect=_fake_cli):
                rep = synthesize.synthesize_domain(
                    domain="threadpool",
                    repo=repo,
                    knowledge_dir=kdir,
                    max_records=0,
                    batch_size=2,
                )
            # 5 records with batch_size=2 -> 3 map batches + 1 reduce merge = 4 calls
            self.assertEqual(len(calls), 4)
            self.assertEqual(rep["total_evidence"], 5)
            self.assertEqual(rep["used_evidence"], 5)
            self.assertEqual(rep["truncated_count"], 0)

    def test_router_diff_extraction_and_strict_blind_mode(self) -> None:
        diff_text = (
            "diff --git a/src/gausskernel/optimizer/commands/tablecmds.cpp b/src/gausskernel/optimizer/commands/tablecmds.cpp\n"
            "--- a/src/gausskernel/optimizer/commands/tablecmds.cpp\n"
            "+++ b/src/gausskernel/optimizer/commands/tablecmds.cpp\n"
            "@@ -1,1 +1,2 @@\n"
            "+int x;\n"
            "diff --git a/deleted.cpp b/deleted.cpp\n"
            "--- a/deleted.cpp\n"
            "+++ /dev/null\n"
        )
        extracted = router.extract_files_from_diff(diff_text)
        self.assertIn("src/gausskernel/optimizer/commands/tablecmds.cpp", extracted)

        # Verify strict_blind omits test recipes on real knowledge dir
        normal = router.route_knowledge(mode="test", domain="tablecmds_ddl")
        blind = router.route_knowledge(mode="test", domain="tablecmds_ddl", strict_blind=True)
        self.assertGreater(normal["counts"]["L2_test_recipes"], 0)
        self.assertEqual(blind["counts"]["L2_test_recipes"], 0)
        self.assertEqual(blind["L2_test_recipes"], [])
        self.assertEqual(blind["L2_domain_invariants"], normal["L2_domain_invariants"])

    def test_agent_agnostic_export_prompt_and_pluggable_runner(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            kdir = root / "knowledge"
            _write_evidence(kdir, "threadpool", ["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"])
            prompt_file = root / "prompt.txt"
            rc = synthesize.main([
                "--domain", "threadpool",
                "--knowledge-dir", str(kdir),
                "--max-records", "0",
                "--export-prompt", str(prompt_file),
            ])
            self.assertEqual(rc, 0)
            text = prompt_file.read_text(encoding="utf-8")
            self.assertIn("DTS-THREADPOOL-1", text)
            self.assertIn("DTS-THREADPOOL-2", text)

            # Pluggable runner works with any stdin->stdout command (zero Claude CLI)
            echo_script = root / "echo_llm.py"
            echo_script.write_text(
                'import sys, json; _ = sys.stdin.read(); print(json.dumps({"ok": True}))\n',
                encoding="utf-8",
            )
            env = common.invoke_llm("hello", runner=f'"{sys.executable}" "{echo_script}"')
            self.assertEqual(common.extract_json_object(env["result"]), {"ok": True})

    def test_agent_agnostic_blind_eval_scoring_and_gate(self) -> None:
        gt_doc = {
            "schema_version": 2,
            "domain": "tablecmds_ddl",
            "k": 1,
            "provenance": {"domain": "tablecmds_ddl"},
            "holdout_cases": [{
                "case_key": "case_01",
                "id": "DTS-TABLECMDS_DDL-abc1234567",
                "commit": "abc1234567",
                "commit_date": "2026-05-01",
                "subject": "fix subpartition index",
                "file": "src/gausskernel/optimizer/commands/tablecmds.cpp",
                "hunks": [{"anchor": 100, "span": 5, "header": "ATExecAddIndex()", "function": "ATExecAddIndex", "changed_tokens": ["RelationIsSubPartitioned"]}],
                "functions": ["ATExecAddIndex"],
                "changed_tokens": ["RelationIsSubPartitioned"],
                "routed_counts": {"L2_domain": 1},
                "valid_knowledge_ids": ["DOM-TABL-001"],
                "task_ids": {"A": ["case_01_A_t1"], "B": ["case_01_B_t1"], "C": ["case_01_C_t1"]},
            }],
            "post_fix_negatives": [{
                "neg_key": "neg_01",
                "id": "DTS-TABLECMDS_DDL-abc1234567",
                "commit": "abc1234567",
                "file": "src/gausskernel/optimizer/commands/tablecmds.cpp",
                "hunks": [{"anchor": 100, "span": 5, "header": "ATExecAddIndex()", "function": "ATExecAddIndex", "changed_tokens": ["RelationIsSubPartitioned"]}],
                "functions": ["ATExecAddIndex"],
                "changed_tokens": ["RelationIsSubPartitioned"],
                "valid_knowledge_ids": ["DOM-TABL-001"],
                "task_ids": {"neg_A": "neg_01_neg_A", "neg_B": "neg_01_neg_B"},
            }],
        }
        responses_doc = {
            "agent": "any-host-agent",
            "responses": {
                "case_01_A_t1": {"findings": []},
                "case_01_B_t1": {"findings": [{
                    "line_range": "98-104",
                    "function": "ATExecAddIndex",
                    "cited_knowledge_ids": ["DOM-TABL-001", "FAKE-999"],
                    "root_cause": "Missing RelationIsSubPartitioned check",
                    "confidence": "high",
                }]},
                "case_01_C_t1": {"findings": []},
                "neg_01_neg_A": {"findings": []},
                "neg_01_neg_B": {"findings": []},
            },
        }
        rep = run_ab.score_blind_responses(responses_doc=responses_doc, gt_doc=gt_doc)
        self.assertEqual(rep["gate"]["verdict"], "GO")
        self.assertEqual(rep["totals"]["B_hits"], 1)
        self.assertEqual(rep["totals"]["B_cited_trials"], 1)
        # Fabricated citation must be stripped from verified citations
        self.assertEqual(rep["holdout_cases"][0]["arm_B"][0]["cited_knowledge_ids"], ["DOM-TABL-001"])
        self.assertEqual(rep["holdout_cases"][0]["arm_B"][0]["fabricated_citations"], ["FAKE-999"])

    def test_skill_manifests_exist_with_valid_frontmatter(self) -> None:
        for rel, expected_name in (
            ("SKILL.md", "gaussdb-dts-knowledge"),
            ("skills/dts-kb-eval/SKILL.md", "dts-kb-eval"),
        ):
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing {rel}")
            meta, _ = okf.parse_frontmatter(p.read_text(encoding="utf-8"))
            self.assertEqual(meta.get("name"), expected_name)
            self.assertTrue(meta.get("description"))

    def test_cluster_rejects_typos_incubates_singles_and_promotes_cross_domain_l1(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            kdir = Path(td) / "knowledge"
            (kdir / "evidence").mkdir(parents=True)
            # Domain A: 1 typo (rejected), 1 compat_mode (cross-domain -> L1), 1 single-only partition (incubating)
            rows_a = [
                {"id": "DTS-A-1", "domain": "tablecmds_ddl", "commits": ["aaaa111111"], "commit_date": "2025-01-01",
                 "title": "fix code style typo", "files": ["a.cpp"], "functions": ["f0"], "symbols": [], "diff_excerpt": ""},
                {"id": "DTS-A-2", "domain": "tablecmds_ddl", "commits": ["aaaa222222"], "commit_date": "2025-02-01",
                 "title": "fix b_format index", "files": ["a.cpp"], "functions": ["f1"], "symbols": ["DB_IS_CMPT"], "diff_excerpt": "DB_IS_CMPT(B_FORMAT)"},
                {"id": "DTS-A-3", "domain": "tablecmds_ddl", "commits": ["aaaa333333"], "commit_date": "2025-03-01",
                 "title": "fix subpartition", "files": ["a.cpp"], "functions": ["f2"], "symbols": ["RelationIsSubPartitioned"], "diff_excerpt": "RelationIsSubPartitioned"},
            ]
            # Domain B: 1 compat_mode (corroborates Domain A -> auto-promoted to L1!)
            rows_b = [
                {"id": "DTS-B-1", "domain": "threadpool", "commits": ["bbbb111111"], "commit_date": "2025-04-01",
                 "title": "fix dolphin guc report", "files": ["b.cpp"], "functions": ["g1"], "symbols": ["b_format_behavior_compat_options"], "diff_excerpt": "b_format_behavior_compat_options"},
            ]
            (kdir / "evidence" / "tablecmds_ddl.jsonl").write_text("\n".join(json.dumps(r) for r in rows_a) + "\n", encoding="utf-8")
            (kdir / "evidence" / "threadpool.jsonl").write_text("\n".join(json.dumps(r) for r in rows_b) + "\n", encoding="utf-8")

            cdoc, idoc = cluster.build_clusters(knowledge_dir=kdir)
            self.assertEqual(cdoc["summary"]["rejected_non_reusable"], 1)
            self.assertEqual(cdoc["summary"]["incubating_clusters"], 1)
            self.assertEqual(idoc["clusters"][0]["pattern_key"], "partition_and_storage_variant_dispatch")
            self.assertEqual(cdoc["summary"]["promoted_L1_clusters"], 1)
            self.assertEqual(cdoc["promoted_L1"][0]["pattern_key"], "compat_mode_semantic_branch")
            self.assertEqual(cdoc["promoted_L1"][0]["domains"], ["tablecmds_ddl", "threadpool"])

    def test_verify_min_evidence_blocks_single_commit_overfit_and_okf_preserves_trigger_pattern(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _make_mini_repo(root)
            kdir = root / "knowledge"
            _write_evidence(kdir, "threadpool", ["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"])
            guc_path = "src/common/backend/utils/misc/guc.cpp"
            synthesize.persist_synthesized_pack(
                domain="threadpool",
                synthesized={
                    "L1_global": [],
                    "L2_domain": [{
                        "id": "DOM-THRE-001",
                        "pattern_key": "guc_callback_and_config_safety",
                        "title": "GUC callback safety",
                        "paths": [guc_path],
                        "symbols": ["InitializeOneGUCOption"],
                        "trigger_pattern": "Any GUC check/assign callback modifying shared state",
                        "invariant": "Must guard g_instance writes under threadpool",
                        "dev_check": "Check threadpool guard",
                        "negative_control": "Postmaster startup is fine",
                        "examples": "InitializeOneGUCOption",
                        "evidence": ["DTS-THREADPOOL-1"],
                    }],
                    "L3_files": [],
                    "test_recipes": [],
                    "exclusions": [],
                },
                repo=repo,
                knowledge_dir=kdir,
                evidence_ids=["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"],
            )
            # Round-trip check for trigger_pattern and examples in OKF .md
            doc = okf.load_knowledge_pack(kdir / "domains" / "threadpool" / "knowledge.md")
            self.assertEqual(doc["items"][0]["pattern_key"], "guc_callback_and_config_safety")
            self.assertIn("GUC check/assign", doc["items"][0]["trigger_pattern"])
            self.assertEqual(doc["items"][0]["examples"], "InitializeOneGUCOption")

            # min_evidence=2 MUST reject this 1-evidence rule as overfit
            vrep = verify.verify_knowledge(repo=repo, knowledge_dir=kdir, require_witness=True, min_evidence=2)
            self.assertEqual(vrep["status"], "FAIL")
            self.assertTrue(any("overfit risk" in f for f in vrep["failures"]))

    def test_sibling_split_ensures_disjoint_commits_and_functions(self) -> None:
        cobj = {
            "pattern_key": "test_pat",
            "members": [
                {"id": "I1", "commit": "c1", "commit_date": "2025-01-01"},
                {"id": "I2", "commit": "c2", "commit_date": "2025-02-01"},
                {"id": "I3", "commit": "c3", "commit_date": "2025-03-01"},
                {"id": "I4", "commit": "c4", "commit_date": "2025-04-01"},
            ],
        }
        ev = {
            "I1": {"id": "I1", "full_commit": "c1", "files": ["a.cpp"], "functions": ["FuncA"]},
            "I2": {"id": "I2", "full_commit": "c2", "files": ["b.cpp"], "functions": ["FuncB"]},
            "I3": {"id": "I3", "full_commit": "c3", "files": ["a.cpp"], "functions": ["FuncA"]},  # same func as I1 -> skipped
            "I4": {"id": "I4", "full_commit": "c4", "files": ["d.cpp"], "functions": ["FuncD"]},  # unseen func -> picked!
        }
        train, sibs = run_generalization.select_sibling_split(cobj, ev, train_size=2, test_size=2)
        self.assertEqual([r["id"] for r in train], ["I1", "I2"])
        self.assertEqual([r["id"] for r in sibs], ["I4"])

    def test_clean_rejects_trivial_coding_mistakes_and_auto_prunes_kb(self) -> None:
        # 1. Pre-synthesis evidence triage: reject typos, missing return, bare null check, log-only
        records = [
            {"id": "R1", "domain": "tablecmds_ddl", "commits": ["a1"], "title": "add missing return in foo",
             "files": ["a.cpp"], "functions": ["foo"], "symbols": [], "diff_excerpt": "+ return;\n"},
            {"id": "R2", "domain": "tablecmds_ddl", "commits": ["a2"], "title": "fix null pointer check",
             "files": ["a.cpp"], "functions": ["bar"], "symbols": [], "diff_excerpt": "+ if (ptr == NULL) {\n+ return;\n+ }\n"},
            {"id": "R3", "domain": "dms_ondemand", "commits": ["a3"], "title": "fix log message",
             "files": ["b.cpp"], "functions": ["baz"], "symbols": ["DMS"], "diff_excerpt": "+ ereport(LOG, (errmsg(\"hi\")));\n"},
            {"id": "R4", "domain": "tablecmds_ddl", "commits": ["a4"], "title": "fix subpartition index rebuild",
             "files": ["tablecmds.cpp"], "functions": ["ATExecAddIndex"], "symbols": ["RelationIsSubPartitioned"],
             "diff_excerpt": "+ if (RelationIsSubPartitioned(rel)) {\n+   oids = RelationGetSubPartitionOidList(rel);\n+ }\n"},
        ]
        kept, rejected = clean.filter_evidence_records(records)
        self.assertEqual([r["id"] for r in kept], ["R4"])
        self.assertEqual({r["id"] for r in rejected}, {"R1", "R2", "R3"})

        # 2. Post-synthesis KB auto-pruning (--apply removes 1-evidence overfit & empty L3)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _make_mini_repo(root)
            kdir = root / "knowledge"
            _write_evidence(kdir, "threadpool", ["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"])
            guc_path = "src/common/backend/utils/misc/guc.cpp"
            synthesize.persist_synthesized_pack(
                domain="threadpool",
                synthesized={
                    "L1_global": [],
                    "L2_domain": [
                        {
                            "id": "DOM-KEEP",
                            "title": "Solid multi-evidence rule",
                            "paths": [guc_path],
                            "symbols": ["InitializeOneGUCOption"],
                            "invariant": "Backed by 2 DTS",
                            "negative_control": "Valid case",
                            "evidence": ["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"],
                        },
                        {
                            "id": "DOM-DROP",
                            "title": "Single-commit overfit rule",
                            "paths": [guc_path],
                            "symbols": ["InitializeOneGUCOption"],
                            "invariant": "Only 1 DTS",
                            "negative_control": "Valid case",
                            "evidence": ["DTS-THREADPOOL-1"],
                        },
                    ],
                    "L3_files": [{
                        "id": "FIL-DROP",
                        "file": guc_path,
                        "title": "Single-commit L3",
                        "paths": [guc_path],
                        "symbols": ["InitializeOneGUCOption"],
                        "invariant": "Only 1 DTS",
                        "negative_control": "Valid case",
                        "evidence": ["DTS-THREADPOOL-1"],
                    }],
                    "test_recipes": [],
                    "exclusions": [],
                },
                repo=repo,
                knowledge_dir=kdir,
                evidence_ids=["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"],
            )
            rep = clean.clean_knowledge_base(repo=repo, knowledge_dir=kdir, min_evidence=2, apply=True)
            self.assertEqual(rep["kb_pruning"]["pruned_count"], 2)
            self.assertEqual(len(rep["kb_pruning"]["removed_l3_files"]), 1)
            dom_doc = okf.load_knowledge_pack(kdir / "domains" / "threadpool" / "knowledge.md")
            self.assertEqual([it["id"] for it in dom_doc["items"]], ["DOM-KEEP"])
            self.assertFalse((kdir / "files" / f"{common.safe_file_slug(guc_path)}.md").exists())

    def test_factcheck_exports_diffs_and_head_window_and_prunes_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _make_mini_repo(root)
            kdir = root / "knowledge"
            _write_evidence(kdir, "threadpool", ["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"])
            guc_path = "src/common/backend/utils/misc/guc.cpp"
            synthesize.persist_synthesized_pack(
                domain="threadpool",
                synthesized={
                    "L1_global": [],
                    "L2_domain": [
                        {
                            "id": "DOM-GOOD",
                            "title": "Accurate rule",
                            "paths": [guc_path],
                            "symbols": ["InitializeOneGUCOption"],
                            "invariant": "Backed by diffs",
                            "negative_control": "Valid case",
                            "evidence": ["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"],
                        },
                        {
                            "id": "DOM-BAD",
                            "title": "Inverted polarity rule",
                            "paths": [guc_path],
                            "symbols": ["AssignSharedGuc"],
                            "invariant": "Wrong polarity claim",
                            "negative_control": "Valid case",
                            "evidence": ["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"],
                        },
                    ],
                    "L3_files": [],
                    "test_recipes": [],
                    "exclusions": [],
                },
                repo=repo,
                knowledge_dir=kdir,
                evidence_ids=["DTS-THREADPOOL-1", "DTS-THREADPOOL-2"],
            )
            pack_path = kdir / "domains" / "threadpool" / "knowledge.md"
            bundle = factcheck.build_factcheck_bundle(pack_path=pack_path, repo=repo, knowledge_dir=kdir)
            self.assertEqual(bundle["rule_count"], 2)
            self.assertIn("InitializeOneGUCOption", bundle["prompt"])
            self.assertIn("DTS-THREADPOOL-1", bundle["prompt"])
            self.assertIn("int x = 1;", bundle["prompt"])  # real HEAD source window embedded

            verdicts = {
                "verdicts": [
                    {"id": "DOM-GOOD", "verdict": "PASS", "issues": [], "suggested_fix": ""},
                    {"id": "DOM-BAD", "verdict": "REJECT", "issues": ["Polarity inverted"], "suggested_fix": ""},
                ]
            }
            rep = factcheck.apply_factcheck_verdicts(
                pack_path=pack_path,
                verdicts_doc=verdicts,
                knowledge_dir=kdir,
                prune_rejected=True,
            )
            self.assertEqual(rep["status"], "FAIL")
            self.assertEqual(rep["pruned_ids"], ["DOM-BAD"])
            doc_after = okf.load_knowledge_pack(pack_path)
            self.assertEqual([it["id"] for it in doc_after["items"]], ["DOM-GOOD"])

    def test_mine_big_data_statistics_and_sampling(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            kdir = Path(td) / "knowledge"
            (kdir / "evidence").mkdir(parents=True)
            rows = []
            for i in range(1, 5):
                rows.append({
                    "id": f"DTS-DDL-{i}",
                    "domain": "tablecmds_ddl",
                    "commits": [f"aaaa00000{i}"],
                    "commit_date": f"2025-0{i}-01",
                    "title": f"fix subpartition b_format alter table #{i}",
                    "files": [
                        "src/gausskernel/optimizer/commands/tablecmds.cpp",
                        "src/gausskernel/optimizer/commands/indexcmds.cpp",
                    ],
                    "functions": ["ATExecAlterColumnType", "DefineIndex"],
                    "symbols": ["RelationIsSubPartitioned", "DB_IS_CMPT"],
                    "diff_excerpt": "if (RelationIsSubPartitioned(rel) && DB_IS_CMPT(B_FORMAT)) {}",
                })
            # Add a non-reusable typo record that should be filtered out
            rows.append({
                "id": "DTS-DDL-TYPO",
                "domain": "tablecmds_ddl",
                "commits": ["bbbb000001"],
                "commit_date": "2025-05-01",
                "title": "fix code style typo",
                "files": ["src/gausskernel/optimizer/commands/tablecmds.cpp"],
                "functions": ["foo"],
                "symbols": [],
                "diff_excerpt": "",
            })
            (kdir / "evidence" / "tablecmds_ddl.jsonl").write_text(
                "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
            )
            rep = mine.mine_statistics(
                knowledge_dir=kdir,
                min_cochange_support=2,
                min_hotspot_count=2,
                min_feature_pair_support=2,
                max_samples_per_cluster=2,
            )
            self.assertEqual(rep["summary"]["raw_evidence_scanned"], 5)
            self.assertEqual(rep["summary"]["unique_learnable_commits"], 4)
            self.assertEqual(rep["summary"]["rejected_non_learnable"], 1)
            self.assertTrue(any(
                "indexcmds.cpp" in c["file_a"] and "tablecmds.cpp" in c["file_b"] and c["support"] == 4
                for c in rep["co_change_couplings"]
            ))
            self.assertTrue(any(h["function"] == "ATExecAlterColumnType" and h["dts_count"] == 4 for h in rep["function_hotspots"]))
            self.assertTrue(any(
                m["support"] == 4
                for m in rep["feature_matrix"]
            ))
            sampled = mine.sample_representatives(rows[:4], max_samples=2)
            self.assertEqual(len(sampled), 2)

    def test_weekly_sync_detects_resynthesis_queue_and_writes_digest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _make_mini_repo(root)
            kdir = root / "knowledge"
            (kdir / "evidence").mkdir(parents=True)
            rows = [
                {
                    "id": f"DTS-TP-{i}",
                    "domain": "threadpool",
                    "commits": [f"cccc00000{i}"],
                    "commit_date": f"2025-0{i}-10",
                    "title": f"fix guc callback under threadpool #{i}",
                    "files": ["src/common/backend/utils/misc/guc.cpp"],
                    "functions": ["InitializeOneGUCOption"],
                    "symbols": ["InitializeOneGUCOption", "g_instance"],
                    "diff_excerpt": "InitializeOneGUCOption();",
                }
                for i in range(1, 7)
            ]
            (kdir / "evidence" / "threadpool.jsonl").write_text(
                "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
            )
            rep = weekly_sync.run_weekly_sync(
                knowledge_dir=kdir,
                repo=repo,
                min_delta_to_resynth=5,
                min_evidence=2,
                execute=False,
            )
            self.assertIn("threadpool", [q["domain"] for q in rep["resynthesis_queue"]])
            digest_path = Path(rep["digest_path"])
            self.assertTrue(digest_path.is_file())
            self.assertIn("DTS 知识库每周增量同步周报", digest_path.read_text(encoding="utf-8"))

    def test_strict_paired_acceptance_gate_blocks_parse_error_illusion(self) -> None:
        # Case 1: Arm A has parse_ok=False (0/0), Arm B hits (1/1) -> unpaired, must NOT count toward paired hits
        # Case 2: All 3 arms parse_ok=True, A=1, B=1, C=1 -> paired tie (B=1, A=1, C=1) -> must be NO-GO!
        cases = [
            {
                "file": "src/gausskernel/optimizer/commands/tablecmds.cpp",
                "arm_A": [{"parse_ok": False, "hit_gt": False, "findings": []}],
                "arm_B": [{"parse_ok": True, "hit_gt": True, "cited_knowledge_ids": ["DOM-1"], "findings": [{}]}],
                "arm_C": [{"parse_ok": True, "hit_gt": False, "findings": []}],
            },
            {
                "file": "src/gausskernel/optimizer/commands/tablecmds.cpp",
                "arm_A": [{"parse_ok": True, "hit_gt": True, "findings": [{}]}],
                "arm_B": [{"parse_ok": True, "hit_gt": True, "cited_knowledge_ids": ["DOM-1"], "findings": [{}]}],
                "arm_C": [{"parse_ok": True, "hit_gt": True, "findings": [{}]}],
            },
        ]
        totals = run_ab._summarize_totals(
            cases,
            negatives=[],
            trained_files={"src/gausskernel/optimizer/commands/tablecmds.cpp"},
        )
        # Raw B_hits=2 > A_hits=1, BUT paired_B_hits=1 == paired_A_hits=1 == paired_C_hits=1
        self.assertEqual(totals["B_hits"], 2)
        self.assertEqual(totals["A_hits"], 1)
        self.assertEqual(totals["paired_valid_trials"], 1)
        self.assertEqual(totals["paired_A_hits"], 1)
        self.assertEqual(totals["paired_B_hits"], 1)
        self.assertEqual(totals["paired_C_hits"], 1)
        self.assertEqual(totals["in_scope_paired_trials"], 1)
        self.assertEqual(totals["in_scope_B_hits"], 1)
        gate = run_ab.evaluate_acceptance_gate(totals)
        self.assertTrue(gate["paired_only"])
        self.assertEqual(gate["verdict"], "NO-GO")
        self.assertFalse(gate["checks"]["B_beats_A_and_C_hits"])


if __name__ == "__main__":
    unittest.main()
