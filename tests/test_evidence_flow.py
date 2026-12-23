import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "pipeline"), str(ROOT / "eval")]
import audit_holdouts
import common
import extract
import synthesize


class EvidenceFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.domain = "tablecmds_ddl"
        self.sha = "abc1234567" + "0"*30
        self.item = {"id": "DTS-TABLECMDS_DDL-abc1234567", "commit": self.sha, "files": [],
                     "subject": "fix column matching", "commit_date": "2025-10-02"}
        self.split = {"domain": self.domain, "train": [self.item], "holdout": []}
        self.ticket = {"dts_id": "ISSUE-112", "mr_commits": [self.sha[:10]], "title": "列名匹配",
                       "scenario": "B 模式大小写混用", "repro": "添加混合大小写的自增列",
                       "expected_result": "接受已有的匹配索引", "dev_rca": "列名比较缺少兼容分支"}

    def ingest(self, tickets=None):
        return extract.extract_records_from_split(split_data=self.split, repo=self.root,
                                                  knowledge_dir=self.root, tickets=tickets)

    def test_ticket_enrichment_reaches_synthesis_and_does_not_duplicate_diff(self):
        with patch.object(extract, "extract_diff_and_anchors", return_value=("+abc", ["fn"], [])) as diff:
            self.assertEqual(self.ingest()["added"], 1)
            self.assertEqual(self.ingest([self.ticket])["updated"], 1)
            self.assertEqual(self.ingest([self.ticket])["skipped"], 1)
            self.assertEqual(self.ingest()["skipped"], 1)
            diff.assert_called_once()
        data = extract.load_evidence(self.root / "evidence" / (self.domain+".jsonl"))
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["diff_excerpt"], "+abc")
        self.assertEqual(data[0]["ticket_id"], "ISSUE-112")
        self.assertEqual(data[0]["source_quality"], "ticket_enriched")
        # A singleton is previewable, but must not trigger a model call or a formal rule.
        with patch.object(common, "invoke_claude_cli") as call:
            rep = synthesize.synthesize_domain(domain=self.domain, repo=self.root, knowledge_dir=self.root)
            call.assert_not_called()
            self.assertEqual(rep["published"], [])
        prompt = synthesize.build_synthesis_prompt(domain=self.domain, knowledge_dir=self.root)["prompt"]
        for field in ("dts_id", "title", "scenario", "repro", "expected_result", "dev_rca"):
            self.assertIn(self.ticket[field], prompt)
        self.assertIn("+abc", prompt)

    def test_multi_mr_ticket_cannot_bridge_time_split(self):
        self.ticket["mr_commits"].append("1234567eee")
        self.split["holdout"] = [dict(self.item, commit="1234567eee"+"f"*30)]
        with self.assertRaisesRegex(ValueError, "holdout"):
            self.ingest([self.ticket])
        self.assertFalse((self.root / "evidence").exists())

    def test_unknown_source_id_cannot_replace_existing_pack(self):
        old = self.root / "domains" / self.domain / "knowledge.json"
        common.atomic_write_json(old, {"previous":True})
        with self.assertRaisesRegex(ValueError, "UNKNOWN"):
            synthesize.persist_synthesized_pack(domain=self.domain, repo=self.root, knowledge_dir=self.root,
                evidence_ids=[self.item["id"]], synthesized={"test_recipes":[{"id":"TR", "evidence":["UNKNOWN"]}]})
        self.assertEqual(common.load_json(old), {"previous":True})

    def test_audit_preserves_original_and_removes_prior_and_cross_domain_training_cases(self):
        item = dict(self.item, commit_date="2026-02-10",
                    files=["src/common/backend/parser/parse_type.cpp","src/gausskernel/optimizer/commands/indexcmds.cpp"])
        split = dict(self.split, train=[], cutoff_date="2026-01-01", counts={"holdout":3},
                     holdout=[item, dict(item,commit="a"*40),dict(item,commit="b"*40)])
        original = self.root / "splits" / (self.domain+".json")
        common.atomic_write_json(original,split)
        common.atomic_write_text(self.root/"evidence"/"other.jsonl",json.dumps({"commits":["a"*10]}))
        first_run = self.root / "pilot.json"
        common.atomic_write_json(first_run, {"holdout_cases":[{"commit":"b"*10}]})
        dest = self.root/"audited"
        result = audit_holdouts.prepare_holdouts(self.root, common.CONFIG_DIR, dest, [first_run])
        self.assertEqual(result["distinct_holdouts"],1)
        self.assertEqual(result["overlap_with_train_or_previous"],[])
        self.assertEqual(common.load_json(original),split)
        self.assertEqual(common.load_json(dest/original.name)["holdout"][0]["files"][0], item["files"][1])
