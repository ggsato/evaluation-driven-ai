"""Offline tests. Run with python -m unittest discover -s <study>/tests."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(EXPERIMENTS))
import evaluate
import experiment008 as e8


class EvaluationTests(unittest.TestCase):
    def test_archived_replay(self):
        result = evaluate.replay()
        self.assertEqual(result["archive_files_verified"], 8)
        self.assertEqual([r["score"] for r in result["experiment007"]], [1.0, 1/3])
        exp = result["experiment008"]
        self.assertEqual(exp["worker_evaluations_verified"], 52)
        self.assertEqual(exp["baseline_evaluations_verified"], 4)
        self.assertEqual(exp["strict_summary"]["seed"]["mean_score"], .75)
        self.assertEqual(exp["strict_summary"]["optimized"]["mean_score"], 1.)
        self.assertEqual(exp["post_hoc_numeric_string_diagnostic"],
                         {"seed": 1.0, "optimized": 1.0})

    def test_demo_valid_distinct_profiles(self):
        report = e8.score((EXPERIMENTS / "examples/hypotheses.json").read_text(
            encoding="utf-8"), evaluate.cases_by_id()["T01"])
        self.assertEqual(report["score"], 1.0)
        self.assertEqual(report["distinct_service_profiles"], 3)

    def test_bad_type_is_not_accepted_by_strict_evaluator(self):
        c = evaluate.cases_by_id()["T01"]
        obj = json.loads(e8.arithmetic_baseline(c))
        obj["hypotheses"][0]["histogram"]["6"] = "162"
        report = e8.score(json.dumps(obj), c)
        self.assertFalse(report["items"][0]["valid"])
        self.assertLess(report["score"], 1.)

    def test_duplicate_hypothesis(self):
        c = evaluate.cases_by_id()["T01"]
        obj = json.loads(e8.arithmetic_baseline(c))
        obj["hypotheses"] = [copy.deepcopy(obj["hypotheses"][0])] * 3
        self.assertEqual(e8.score(json.dumps(obj), c)["score"], 1/3)

    def test_analyze_four_hypotheses(self):
        c = evaluate.cases_by_id()["T01"]
        raw = (EXPERIMENTS / "examples/hypotheses_mixed.json").read_text(encoding="utf-8")
        report = evaluate.analyze(raw, c)
        self.assertEqual(report["valid_count"], 4)
        self.assertNotIn("score", report)
        mixed = report["items"][3]
        self.assertEqual(mixed["mean_demand"], 6.015)
        self.assertEqual(mixed["mean_served_by_capacity"],
                         {6: 5.645, 7: 5.955, 8: 6.015, 9: 6.015, 10: 6.015, 11: 6.015})
        self.assertEqual(e8.score(raw, c)["score"], 0.0)

    def test_analyze_single_duplicate_and_invalid(self):
        c = evaluate.cases_by_id()["T01"]
        h = json.loads(e8.arithmetic_baseline(c))["hypotheses"][0]
        one = evaluate.analyze(json.dumps({"hypotheses": [h]}), c)
        self.assertEqual(one["valid_count"], 1)
        bad = copy.deepcopy(h)
        bad["histogram"]["6"] -= 1
        many = evaluate.analyze(json.dumps({"hypotheses": [h, h, bad]}), c)
        self.assertEqual(many["valid_count"], 2)
        self.assertFalse(many["items"][2]["valid"])
        self.assertTrue(many["items"][2]["errors"])
        self.assertFalse(evaluate.analyze('{"hypotheses":[]}', c)["format_ok"])
        self.assertFalse(evaluate.analyze('{"hypotheses":[],"hypotheses":[1]}', c)["format_ok"])

    def test_analyze_cli(self):
        p = subprocess.run([sys.executable, str(EXPERIMENTS / "evaluate.py"),
                            "analyze", "--input",
                            str(EXPERIMENTS / "examples/hypotheses_mixed.json")],
                           check=True, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(p.stdout)["valid_count"], 4)

    def test_offline_cli_demo_and_score(self):
        p = subprocess.run([sys.executable, str(EXPERIMENTS / "evaluate.py"),
                            "demo"], check=True, capture_output=True, text=True)
        self.assertIn("Valid hypotheses: 3/3", p.stdout)
        p = subprocess.run([sys.executable, str(EXPERIMENTS / "evaluate.py"),
                            "score", "--case", "T01", "--input",
                            str(EXPERIMENTS / "examples" / "hypotheses.json")],
                           check=True, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(p.stdout)["score"], 1.)


if __name__ == "__main__":
    unittest.main()
