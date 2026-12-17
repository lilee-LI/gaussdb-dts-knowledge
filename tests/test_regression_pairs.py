"""Regression-test provenance is supplied to Test Agents without polluting Dev prompts."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "pipeline"), str(ROOT / "runtime")]
import common
import router
import regression_pairs


class RegressionSourcesTests(unittest.TestCase):
    def test_pairs_require_same_revision_and_suite_and_allow_subdirs(self):
        a, b = "a"*40, "b"*40
        log = (f"@@{a}\nsrc/test/regress/sql/f/t.sql\nsrc/test/regress/expected/f/t.out\n"
               f"other/sql/s.sql\ndifferent/expected/s.out\nsql/only.sql\n"
               f"@@{b}\nexpected/only.out\nsrc/test/regress/expected/f/t.out\n")
        found = regression_pairs.parse_history(log)
        self.assertEqual(found[a], [{"sql": "src/test/regress/sql/f/t.sql",
                                      "expected": "src/test/regress/expected/f/t.out"}])
        self.assertEqual(found[b], [])

    def test_source_is_linked_only_to_its_own_test_recipe(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = {"test_recipes":[{"id": "T1", "evidence":["D1"]}, {"id": "T2", "evidence":["D2"]}]}
            common.atomic_write_json(root/"domains/tablecmds_ddl/knowledge.json",data)
            ref = {"commit":"a"*40,"sql":"suite/sql/i.sql","expected":"suite/expected/i.out"}
            common.atomic_write_json(root/"regression_pairs.json",{"by_incident":{"D1":[ref]}})
            d = router.route_knowledge(knowledge_dir=root,domain="tablecmds_ddl",mode="dev")
            t = router.route_knowledge(knowledge_dir=root,domain="tablecmds_ddl",mode="test")
            self.assertNotIn("i.out",str(d))
            self.assertEqual(t["L2_test_recipes"][0]["regression_sources"],[ref])
            self.assertFalse(t["L2_test_recipes"][1].get("regression_sources"))
            self.assertIn("suite/expected/i.out",router.render_prompt_context(t))
