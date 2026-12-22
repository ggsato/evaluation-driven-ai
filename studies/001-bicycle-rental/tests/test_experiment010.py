"""Offline tests for the 010 diagnosis; no model server required."""
import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import experiment009 as e9
import experiment010 as e10


class DiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = e10.load_source()

    def test_reuse_exact_cases_and_prompts(self):
        self.assertEqual(self.source["cases"], e9.markets(self.source["settings"]["seed"]))
        obs, inputs = e10.c03_inputs(self.source)
        self.assertEqual(set(obs), {6, 7})
        run = next(r for r in self.source["runs"] if r["case"] == "C03" and r["method"] == "ai")
        self.assertEqual(inputs["with_previous"], run["events"][1]["messages"])
        expected = copy.deepcopy(inputs["with_previous"])
        expected[-1]["content"] = "".join(
            line for line in expected[-1]["content"].splitlines(keepends=True)
            if not line.startswith("前回のあなたの回答: "))
        self.assertEqual(expected, inputs["without_previous"])
        self.assertEqual(inputs["interview"][:2], inputs["with_previous"])
        self.assertEqual(inputs["interview"][2]["content"], run["events"][1]["raw"])

    def test_diagnostic_uses_original_evaluator(self):
        obs, _ = e10.c03_inputs(self.source)
        correct = e9.baseline_answer(obs)
        for condition in ("with_previous", "without_previous", "interview"):
            answer = ({"corrected_answer": correct, "explanation": "test"}
                      if condition == "interview" else correct)
            r = e10.diagnose(self.source, condition, lambda _: (answer, {}))
            self.assertEqual(r["evaluation"]["exact_unmet_range"], [132, 660])
            self.assertTrue(r["evaluation"]["range_exact"])

    def test_interview_bad_correction(self):
        r = e10.diagnose(self.source, "interview",
                        lambda _: ({"corrected_answer": "invalid"}, {}))
        self.assertFalse(r["evaluation"]["range_exact"])

    def test_payload_only_budget_changed(self):
        args = SimpleNamespace(model="gpt-oss-20b", base_url="http://localhost:1234/v1")
        obs = {6: e9.T01}
        msg = e9.messages(obs, False)
        response = {"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}
        with patch("experiment010.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(response)
            # json.load reads response.read(); simulate actual request.
            e10.call_model(args, self.source["settings"], msg)
            actual = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(actual, dict(model=args.model, messages=msg,
                        reasoning_effort="low", temperature=0.3, max_tokens=8192, stream=False))


if __name__ == "__main__":
    unittest.main()
