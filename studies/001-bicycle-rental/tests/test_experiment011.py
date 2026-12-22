"""Offline tests for evidence-based revision; no model calls."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import experiment009 as e9
import experiment011 as e11


class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = e11.load_source()
        cls.runs = {r["case"]:r for r in cls.source["runs"]}

    def test_exact_reference_and_correction_distinction(self):
        expected = {
            "C01": ([0,0], False, [0,0], 0, False),
            "C02": ([0,810], False, [162], 0, True),
            "C03": ([0,810], True, [30], 132, True),
            "C04": ([0,810], True, [0,0], 162, True),
        }
        for case, run in self.runs.items():
            before,after,prev,_=e11.inputs(run)
            ref=e11.reference_revision(before,after,prev)
            self.assertEqual(tuple(ref.values()),expected[case])

    def test_prompt_only_appended_requirement(self):
        for run in self.runs.values():
            _,_,_,p=e11.inputs(run)
            self.assertEqual(p["standard"],run["events"][1]["messages"])
            self.assertEqual(p["revision"][0],p["standard"][0])
            self.assertEqual(p["revision"][1]["content"],
                             p["standard"][1]["content"]+"\n"+e11.REVISION_INSTRUCTION)

    def test_strict_revision_checks_and_unchanged(self):
        before,after,prev,_=e11.inputs(self.runs["C01"])
        answer=e9.baseline_answer(after)
        answer["revision"]=e11.reference_revision(before,after,prev)
        self.assertTrue(e11.evaluate_revision(answer,before,after,prev)["all_checks_exact"])
        wrong=copy.deepcopy(answer)
        wrong["revision"]["range_changed"]=True
        self.assertFalse(e11.evaluate_revision(wrong,before,after,prev)["all_checks_exact"])
        wrong=copy.deepcopy(answer)
        wrong["revision"]["remaining_days"]=False
        self.assertFalse(e11.evaluate_revision(wrong,before,after,prev)["all_checks_exact"])

    def test_old_evaluator_unchanged_and_new_fields_separate(self):
        run=self.runs["C03"]
        before,after,prev,_=e11.inputs(run)
        ans=e9.baseline_answer(after)
        ans["revision"]=e11.reference_revision(before,after,prev)
        for condition in ("standard","revision"):
            row=e11.compare_case(run,self.source["cases"]["C03"],condition,lambda _: (ans,{}))
            self.assertEqual(row["evaluation"],e9.evaluate(ans,after,self.source["cases"]["C03"],True))
            if condition=="standard":
                self.assertIsNone(row["revision_evaluation"])
            else:
                self.assertTrue(row["revision_evaluation"]["all_checks_exact"])


if __name__ == "__main__":
    unittest.main()
