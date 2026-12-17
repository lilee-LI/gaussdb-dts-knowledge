#!/usr/bin/env python3
"""Unit tests for gaussdb-dts-knowledge (100% isolated temp fixtures, zero hardcoded repo paths)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "runtime"))
sys.path.insert(0, str(ROOT / "eval"))

import collect  # noqa: E402
import common  # noqa: E402
import coverage  # noqa: E402
import extract  # noqa: E402
import router  # noqa: E402
import run_ab  # noqa: E402
import synthesize  # noqa: E402
import verify  # noqa: E402


def _git(repo: Path, *args: str, date: str | None = None) -> None:
    env = None
    if date:
        import os
        env = dict(os.environ)
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


class PipelineEndToEndTests(unittest.TestCase):
    def _make_temp_repo(self, base: Path) -> Path:
        repo = base / "repo"
        repo.mkdir(parents=True)
        _git(repo, "init")
        _git(repo, "config", "user.email", "test@example.com")
        _git(repo, "config", "user.name", "Test")

        f1 = repo / "src/gausskernel/optimizer/commands/tablecmds.cpp"
        f2 = repo / "src/gausskernel/process/threadpool/threadpool_worker.cpp"
        f1.parent.mkdir(parents=True)
        f2.parent.mkdir(parents=True)
        f1.write_text("void ATPrepCmd() {\n  // init\n}\n", encoding="utf-8")
        f2.write_text("void DetachSessionFromThread() {\n  // init\n}\n", encoding="utf-8")
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "initial commit", date="2025-01-01T00:00:00Z")

        # Train commit (< 2026-01-01)
        f1.write_text("void ATPrepCmd() {\n  ATCheckCharsetAlterForImcs();\n}\n", encoding="utf-8")
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "fix: reject IMCS charset alter", date="2025-09-10T00:00:00Z")

        # Holdout commit (>= 2026-01-01)
        f1.write_text("void ATPrepCmd() {\n  ATCheckCharsetAlterForImcs();\n  ATCheckPartitionRule();\n}\n", encoding="utf-8")
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "fix: validate partition alter rule", date="2026-03-15T00:00:00Z")
        return repo

    def test_full_three_tier_lifecycle_and_routing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = self._make_temp_repo(base)
            kdir = base / "knowledge"

            # 1. Time split (zero leakage)
            split = collect.collect_domain_split(
                repo=repo,
                domain="tablecmds_ddl",
                cutoff_date="2026-01-01",
                max_train=10,
                max_holdout=10,
            )
            self.assertEqual(split["counts"]["train"], 1)
            self.assertEqual(split["counts"]["holdout"], 1)

            # 2. Extract evidence
            ext = extract.extract_records_from_split(split_data=split, repo=repo, knowledge_dir=kdir)
            self.assertEqual(ext["added"], 1)
            self.assertEqual(ext["total"], 1)

            # 3. Synthesize offline into L1 / L2 / L3
            syn_input = {
                "L1_global": [
                    {
                        "id": "GLB-001",
                        "title": "全局兼容模式校验",
                        "paths": ["src/gausskernel/optimizer/commands/tablecmds.cpp"],
                        "symbols": ["ATPrepCmd"],
                        "invariant": "全仓兼容模式分支须显式校验。",
                        "dev_check": "检查兼容模式入口。",
                        "negative_control": "标准 PG 模式不触发。",
                        "evidence": [split["train"][0]["id"]],
                    }
                ],
                "L2_domain": [
                    {
                        "id": "DOM-TAB-001",
                        "title": "IMCS 改字符集双入口校验",
                        "paths": ["src/gausskernel/optimizer/commands/tablecmds.cpp"],
                        "symbols": ["ATCheckCharsetAlterForImcs"],
                        "invariant": "IMCS 表禁止改字符集，双入口都要调 ATCheckCharsetAlterForImcs。",
                        "dev_check": "核查 ATPrepCmd 与 sqlcmd_alter_prep_convert_charset。",
                        "negative_control": "非 IMCS 表允许修改字符集。",
                        "evidence": [split["train"][0]["id"]],
                    }
                ],
                "L3_files": [
                    {
                        "id": "FIL-TAB-001",
                        "file": "src/gausskernel/optimizer/commands/tablecmds.cpp",
                        "title": "tablecmds.cpp 分区校验锚点",
                        "paths": ["src/gausskernel/optimizer/commands/tablecmds.cpp"],
                        "symbols": ["ATCheckPartitionRule"],
                        "invariant": "ATPrepCmd 需保留 ATCheckPartitionRule。",
                        "dev_check": "检查 ATPrepCmd。",
                        "negative_control": "只读 DDL 无需校验。",
                        "evidence": [split["train"][0]["id"]],
                    }
                ],
                "test_recipes": [
                    {
                        "id": "TST-TAB-001",
                        "feature_combo": "IMCS x ALTER CHARSET",
                        "runtime_lane": "sql",
                        "preconditions": "IMCSTORED 表",
                        "boundary_inputs": "单条多子命令 ALTER TABLE",
                        "oracle": "必须报错拒绝",
                        "evidence": [split["train"][0]["id"]],
                    }
                ],
                "exclusions": [],
            }
            syn_path = base / "syn.json"
            syn_path.write_text(json.dumps(syn_input, ensure_ascii=False), encoding="utf-8")
            syn_rep = synthesize.synthesize_domain(
                domain="tablecmds_ddl", repo=repo, knowledge_dir=kdir, input_json=syn_path
            )
            self.assertEqual(syn_rep["L1_global_total"], 1)
            self.assertEqual(syn_rep["L2_domain_items"], 1)
            self.assertEqual(syn_rep["L3_file_items"], 1)

            # 4. Verify witness & schema strictly
            ver = verify.verify_knowledge(repo=repo, knowledge_dir=kdir, require_witness=True)
            self.assertEqual(ver["status"], "PASS", ver)

            # 5. Coverage ledger
            cov = coverage.build_coverage(knowledge_dir=kdir)
            self.assertEqual(cov["totals"]["L1_global_items"], 1)
            self.assertEqual(cov["totals"]["L2_domain_items"], 1)
            self.assertEqual(cov["totals"]["L3_file_items"], 1)

            # 6. 3-tier routing checks:
            # 6a. Exact hit on tablecmds.cpp -> L1 + L2 + L3 all loaded
            r_hit = router.route_knowledge(
                mode="dev",
                files=["src/gausskernel/optimizer/commands/tablecmds.cpp"],
                knowledge_dir=kdir,
            )
            self.assertEqual(r_hit["counts"]["L1_global"], 1)
            self.assertEqual(r_hit["counts"]["L2_domain"], 1)
            self.assertEqual(r_hit["counts"]["L3_file"], 1)

            # 6b. Different file in SAME domain -> L1 + L2 loaded, L3 NOT loaded
            r_dom = router.route_knowledge(
                mode="test",
                files=["src/gausskernel/optimizer/commands/indexcmds.cpp"],
                knowledge_dir=kdir,
            )
            self.assertEqual(r_dom["counts"]["L1_global"], 1)
            self.assertEqual(r_dom["counts"]["L2_domain"], 1)
            self.assertEqual(r_dom["counts"]["L2_test_recipes"], 1)
            self.assertEqual(r_dom["counts"]["L3_file"], 0)

            # 6c. Unrelated domain (threadpool) -> ONLY L1 loaded, L2 & L3 NOT loaded
            r_other = router.route_knowledge(
                mode="dev",
                files=["src/gausskernel/process/threadpool/threadpool_worker.cpp"],
                knowledge_dir=kdir,
            )
            self.assertEqual(r_other["counts"]["L1_global"], 1)
            self.assertEqual(r_other["counts"]["L2_domain"], 0)
            self.assertEqual(r_other["counts"]["L3_file"], 0)

    def test_multi_hunk_scoring_and_stoplist(self) -> None:
        stoplist = common.load_symbol_stoplist()
        hunks = [
            {"anchor": 2668, "span": 1, "header": "void index_drop()", "function": "index_drop", "changed_tokens": ["index_drop"]},
            {"anchor": 2691, "span": 15, "header": "List* get_user_from_index_expressions()", "function": "get_user_from_index_expressions", "changed_tokens": ["proowner", "InvalidOid"]},
        ]
        # Finding on second hunk (2692-2705) must match even when hunk 0 is at 2668
        finding_hunk2 = [{
            "line_range": "2692-2705",
            "function": "get_user_from_index_expressions",
            "root_cause": "nested user function loses proowner and appends InvalidOid",
        }]
        self.assertTrue(
            run_ab.finding_matches_ground_truth(
                finding_hunk2,
                hunks=hunks,
                functions=["index_drop", "get_user_from_index_expressions"],
                changed_tokens=["proowner", "InvalidOid"],
                stoplist=stoplist,
            )
        )
        # Unrelated finding outside all hunks and with only stopwords must NOT match
        finding_noise = [{
            "line_range": "100-110",
            "function": "unrelated_helper",
            "root_cause": "missing return true in else branch",
        }]
        self.assertFalse(
            run_ab.finding_matches_ground_truth(
                finding_noise,
                hunks=hunks,
                functions=["index_drop", "get_user_from_index_expressions"],
                changed_tokens=["proowner", "InvalidOid"],
                stoplist=stoplist,
            )
        )

    def test_exclusions_rationale_rendered_and_exclude_commits_blacklist(self) -> None:
        md = synthesize._render_items_md(
            "Test",
            "sub",
            [],
            exclusions=[{"id": "EXC-001", "title": "Intentional", "rationale": "设计如此，不要误报"}],
        )
        self.assertIn("设计如此，不要误报", md)

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = self._make_temp_repo(base)
            # Add a Chinese-subject fix commit in 2026
            f1 = repo / "src/gausskernel/optimizer/commands/tablecmds.cpp"
            f1.write_text("void ATPrepCmd() {\n  ATCheckCharsetAlterForImcs();\n  ATCheckPartitionRule();\n  ATCheckChineseFix();\n}\n", encoding="utf-8")
            _git(repo, "add", ".")
            _git(repo, "commit", "-m", "修复分区表校验问题", date="2026-04-01T00:00:00Z")

            # Blacklist the first 2026 commit
            first_split = collect.collect_domain_split(repo=repo, domain="tablecmds_ddl", cutoff_date="2026-01-01")
            self.assertEqual(first_split["counts"]["holdout"], 2)
            bl_file = base / "blacklist.txt"
            bl_file.write_text(first_split["holdout"][0]["short_commit"] + "\n", encoding="utf-8")

            second_split = collect.collect_domain_split(
                repo=repo,
                domain="tablecmds_ddl",
                cutoff_date="2026-01-01",
                exclude_commit_files=[bl_file],
            )
            self.assertEqual(second_split["counts"]["holdout"], 1)
            self.assertEqual(second_split["counts"]["excluded_known_commits"], 1)


if __name__ == "__main__":
    unittest.main()
