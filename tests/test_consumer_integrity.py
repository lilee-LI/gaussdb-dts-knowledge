"""Tests for what agents actually receive, without a DB or CLI dependency."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for folder in ("pipeline", "runtime", "eval"):
    sys.path.insert(0, str(ROOT / folder))
import common
import collect
import okf
import router
import synthesize
import verify


class ConsumerIntegrityTests(unittest.TestCase):
    def test_windows_npm_timeout_targets_cli_not_command_wrapper(self):
        with tempfile.TemporaryDirectory() as tmp:
            shim = Path(tmp) / "claude.CMD"
            binary = Path(tmp) / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
            binary.parent.mkdir(parents=True)
            binary.touch()
            shim.write_text(r'"%dp0%\node_modules\@anthropic-ai\claude-code\bin\claude.exe" %*')
            with patch.object(common.shutil, "which", return_value=str(shim)):
                self.assertEqual(common.claude_executable(), str(binary))
                shim.write_text("custom-script %*")
                self.assertEqual(common.claude_executable(), str(shim))

    def test_cross_domain_change_injects_each_domain_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            kdir = Path(tmp)
            files = ["src/gausskernel/optimizer/commands/indexcmds.cpp",
                     "src/gausskernel/optimizer/commands/tablecmds.cpp",
                     "src/gausskernel/process/threadpool/threadpool_worker.cpp"]
            for name in ("tablecmds_ddl", "threadpool", "dms_ondemand"):
                common.atomic_write_json(kdir / "domains" / name / "knowledge.json",
                                         {"items":[{"id": name, "title":"x", "invariant":"test"}],
                                          "test_recipes":[{"id":"T-"+name}]})
            p = router.route_knowledge(mode="test", files=files, knowledge_dir=kdir)
            self.assertEqual([i["id"] for i in p["L2_domain_invariants"]], ["tablecmds_ddl","threadpool"])
            self.assertEqual([i["id"] for i in p["L2_test_recipes"]], ["T-tablecmds_ddl","T-threadpool"])
            self.assertEqual(p["resolved_domain"], "tablecmds_ddl")
            self.assertEqual(p["resolved_domains"], ["tablecmds_ddl", "threadpool"])

    def test_domain_file_first_and_unknown_paths_rejected(self):
        cfg = common.load_domains_config()
        worker = "src/gausskernel/process/threadpool/threadpool_worker.cpp"
        other = "src/gausskernel/process/tcop/postgres.cpp"
        self.assertEqual(collect.order_domain_files([other, worker], "threadpool", cfg), [worker, other])
        self.assertEqual(collect.order_domain_files([other], "threadpool", cfg), [])

    def test_unresolvable_source_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            kdir = Path(tmp)
            common.atomic_write_json(kdir / "domains/d/knowledge.json",
                                     {"evidence_ids":["TRAIN"], "items":[{"id":"D", "title":"T", "invariant":"I",
                                                                         "evidence":["NOT-TRAIN"]}]})
            rep = verify.verify_knowledge(repo=kdir, knowledge_dir=kdir)
            self.assertEqual(rep["status"], "FAIL")
            self.assertIn("NOT-TRAIN", str(rep["failures"]))

    def test_exclusion_details_survive_markdown_and_prompt(self):
        for name in ("statement", "rationale", "why_intentional", "invariant", "description", "detail", "reason"):
            with self.subTest(field=name):
                item = {"title": "例外", "id": "EX-1", name: "此处保留旧值"}
                md = synthesize._render_items_md("T", "S", [], exclusions=[item])
                prompt = router.render_prompt_context({"mode": "test", "resolved_domain": "d", "exclusions": [item]})
                self.assertIn(item[name], md)
                self.assertIn(item[name], prompt)
                self.assertIn(item["id"], prompt)

    def test_empty_exclusion_is_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            kdir = Path(tmp) / "knowledge"
            common.atomic_write_json(kdir / "domains/d/knowledge.json",
                                     {"exclusions": [{"id": "EX-1", "title": "例外"}]})
            rep = verify.verify_knowledge(repo=Path(tmp), knowledge_dir=kdir)
            self.assertEqual(rep["status"], "FAIL")
            self.assertIn("EX-1", str(rep["failures"]))

    def test_same_domain_resynthesis_replaces_its_global_contribution(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, kdir = Path(tmp), Path(tmp) / "knowledge"
            def publish(domain, title):
                pack = {"L1_global": [{"id": "GLB-001", "title": title, "invariant": title}] if title else []}
                synthesize.persist_synthesized_pack(domain=domain, synthesized=pack, repo=repo, knowledge_dir=kdir)
            publish("tablecmds_ddl", "first")
            publish("threadpool", "second")
            publish("tablecmds_ddl", "")
            items = okf.load_knowledge_pack(kdir / "global/knowledge.md")["items"]
            self.assertEqual([it["title"] for it in items], ["second"])

    def test_file_binding_requires_exact_path_even_on_slug_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            kdir = Path(tmp)
            f = "src/abc/def.cpp"
            common.atomic_write_json(kdir / "files" / (common.safe_file_slug(f) + ".json"),
                                     {"file": f, "items": [{"id":"F", "title":"T", "invariant":"I"}]})
            p = router.route_knowledge(files=["src/abc__def.cpp"], knowledge_dir=kdir)
            self.assertEqual(p["counts"]["L3_file"], 0)
            self.assertEqual(router.route_knowledge(files=[f, f], knowledge_dir=kdir)["counts"]["L3_file"], 1)
