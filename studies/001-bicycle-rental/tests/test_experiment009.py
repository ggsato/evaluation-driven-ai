"""Experiment 009 tests; no model or network required."""
import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import experiment009 as m


class LearningTests(unittest.TestCase):
    def test_markets_same_observation_and_reproducible(self):
        ds = m.markets(20261222)
        self.assertEqual(ds, m.markets(20261222))
        for k, h in ds.items():
            self.assertEqual(sum(h), 200)
            self.assertEqual(len(h), 12)
            if k != "C01":
                self.assertEqual(m.observe(h, 6), m.T01)
        self.assertNotEqual(m.unmet(ds["C02"]), m.unmet(ds["C03"]))

    def test_bounds_exact_by_exhaustive_small_tail(self):
        # Two censored days, others fixed at demand zero. Exhaust all pairs.
        hists = []
        for a, b in itertools.product(range(6, 12), repeat=2):
            h = [198] + [0]*11
            h[a] += 1
            h[b] += 1
            hists.append(h)
        for truth in hists:
            for cap in (6, 7, 8):
                obs = {6: m.observe(truth, 6), cap: m.observe(truth, cap)}
                feasible = [m.unmet(h) for h in hists
                            if all(m.observe(h, c) == v for c, v in obs.items())]
                self.assertEqual(m.exact_range(obs), [min(feasible), max(feasible)])

    def test_known_user_example(self):
        truth = [0, 1, 2, 6, 11, 18, 100, 50, 12, 0, 0, 0]
        self.assertEqual(m.unmet(truth), 74)
        r7 = m.run_case(truth, "trial7")
        r8 = m.run_case(truth, "math")
        self.assertEqual(r7["initial_range"], [0, 810])
        self.assertEqual(r7["final_range"], [62, 310])
        self.assertEqual(r8["final_range"], [74, 110])
        self.assertEqual(r7["extra_bike_days"], 200)
        self.assertEqual(r8["extra_bike_days"], 400)

    def test_baseline_sound_and_cost(self):
        ds = m.markets(20261222)
        for case, truth in ds.items():
            before = m.run_case(truth, "observe_only")
            trial7 = m.run_case(truth, "trial7")
            math = m.run_case(truth, "math")
            self.assertGreaterEqual(math["width_reduction"], trial7["width_reduction"])
            self.assertEqual(before["width_reduction"], 0)
            for run in (before, trial7, math):
                self.assertTrue(run["final_claim_exact"])
                lo, hi = run["final_range"]
                self.assertLessEqual(lo, m.unmet(truth))
                self.assertLessEqual(m.unmet(truth), hi)
            if case == "C01":
                self.assertEqual(math["extra_bike_days"], 0)
            if case == "C02":
                self.assertEqual(trial7["final_range"], [0, 0])
                self.assertEqual(math["final_range"], [0, 0])

    def test_truth_containment_not_entire_range(self):
        truth = m.markets(20261222)["C02"]
        obs = {6: m.observe(truth, 6)}
        a = m.baseline_answer(obs)
        a["unmet_range"] = [0, 0]
        r = m.evaluate(a, obs, truth)
        self.assertTrue(r["range_contains_truth"])
        self.assertFalse(r["range_covers_all_possibilities"])
        self.assertFalse(r["range_exact"])

    def test_invalid_hypotheses_and_answers(self):
        truth = m.markets(3)["C03"]
        obs = {6: m.observe(truth, 6)}
        a = m.baseline_answer(obs, 7)
        a["hypotheses"].append([0]*12)
        a["hypotheses"][0][0] = True
        a["next_capacity"] = True
        r = m.evaluate(a, obs, truth)
        self.assertEqual(r["valid_hypotheses"], 1)
        self.assertFalse(r["action_valid"])
        for raw in ('{"x":1,"x":2}', '{"x":NaN}', '[]', 'not JSON'):
            _, err = m.parse_answer(raw)
            self.assertIsNotNone(err)
        self.assertEqual(m.parse_answer('```json\n{}\n```'), ({}, None))

    def test_ai_observation_and_revision_without_truth(self):
        truth = m.markets(17)["C03"]
        calls = []
        def ai(obs, final, previous):
            calls.append((dict(obs), final, previous))
            msg = m.messages(obs, final, previous)
            user = msg[-1]["content"]
            self.assertNotIn("C03", user)
            self.assertNotIn("seed", user)
            ans = m.baseline_answer(obs, None if final else 7)
            return ans, {"messages": msg}
        r = m.run_case(truth, "ai", ai)
        self.assertEqual(len(calls), 2)
        self.assertEqual(set(calls[0][0]), {6})
        self.assertEqual(set(calls[1][0]), {6, 7})
        self.assertIsNone(calls[0][2])
        self.assertEqual(calls[1][2]["next_capacity"], 7)
        self.assertTrue(r["final_claim_exact"])
        self.assertEqual(r["extra_bike_days"], 200)

    def test_ai_invalid_action_no_silent_repair(self):
        truth = m.markets(17)["C03"]
        r = m.run_case(truth, "ai", lambda obs, final, previous:
                       (m.baseline_answer(obs, 11), {}))
        self.assertEqual(len(r["events"]), 1)
        self.assertEqual(r["extra_bike_days"], 0)
        self.assertFalse(r["actions_valid"])

    def test_inconsistent_observation(self):
        with self.assertRaises(ValueError):
            m.exact_range({6:m.T01, 7:[200,0,0,0,0,0,0,0]})


if __name__ == "__main__":
    unittest.main()
