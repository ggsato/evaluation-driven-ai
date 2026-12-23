"""Offline checks for the time-ordered M2 candidate experiment."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(EXPERIMENTS))
import experiment009 as m1
import experiment012 as e


class StaticReferenceTests(unittest.TestCase):
    def test_c03_distinguishes_unmet_and_exact_additional_rentals(self):
        rows = e.static_reference(m1.markets(20261222)["C03"], 100, 60)
        self.assertEqual([r["unmet_range"] for r in rows],
                         [[0, 810], [132, 660], [244, 580]])
        self.assertEqual(rows[0]["choices"]["7"]["extra_rentals"], [0, 162])
        self.assertEqual(rows[0]["choices"]["8"]["extra_rentals"], [0, 324])
        self.assertEqual(rows[1]["choices"]["7"]["extra_rentals"], [132, 132])
        self.assertEqual(rows[1]["choices"]["8"]["extra_rentals"], [132, 264])
        self.assertEqual(rows[2]["choices"]["7"]["extra_rentals"], [132, 132])
        self.assertEqual(rows[2]["choices"]["8"]["extra_rentals"], [244, 244])
        self.assertEqual(rows[2]["choices"]["7"]["incremental_value"], [1200, 1200])
        self.assertEqual(rows[2]["choices"]["8"]["incremental_value"], [400, 400])

    def test_m1_market_definition(self):
        for seed in (1, 20261222, 20261223):
            cases = m1.markets(seed)
            for c in ("C02", "C03", "C04"):
                self.assertEqual(m1.observe(cases[c], 6), m1.T01)
            self.assertEqual(sum(cases["C04"][6:8]), 0)
            self.assertEqual(sum(cases["C04"][8:]), 162)
        self.assertNotEqual(m1.markets(1)["C03"], m1.markets(2)["C03"])


class DecisionTests(unittest.TestCase):
    def test_censored_samples_not_counted_as_negative(self):
        x = e.Evidence()
        x.add(6, 6)
        x.add(7, 7)
        x.add(8, 6)
        x.add(8, 8)
        self.assertEqual(x.n, {6: 4, 7: 3, 8: 2})
        self.assertEqual(x.s, {6: 4, 7: 2, 8: 1})

    def test_validation(self):
        x = e.Evidence()
        for c, r in [(6, 7), (5, 5), (True, 1), (8, -1), (8, 4.0)]:
            with self.assertRaises(ValueError):
                x.add(c, r)
        with self.assertRaises(ValueError):
            e.net([1, 2], [6], 100, 60)

    def test_no_data_structural_bounds(self):
        x = e.decide(e.Evidence(), 100, 60, 600)
        self.assertFalse(x["certified"])
        self.assertEqual(x["incremental_value_bounds"]["8"], [-120, 80])
        self.assertEqual(x["worst_regret_per_day"], {"6": 80, "7": 60, "8": 120})
        self.assertEqual(x["choice"], 7)

    def test_history_can_certify_without_trial(self):
        x = e.Evidence()
        for _ in range(200):
            x.add(6, 5)
        p = e.decide(x, 100, 30, 600)
        self.assertEqual(p["choice"], 6)
        self.assertTrue(p["certified"])
        self.assertEqual(p["counts"]["7"], [0, 0])

    def test_monotone_polygon(self):
        intervals = {6: (0.2, .7), 7: (.4, .9), 8: (.1, .8)}
        pts = e.vertices(intervals)
        self.assertEqual(set(pts), {(.4, .1), (.4, .4), (.7, .1), (.7, .7)})
        self.assertEqual(e.vertices({6: (0, .2), 7: (.5, 1), 8: (0, 1)}), [])

    def test_conflicting_intervals_fallback_is_not_certificate(self):
        class Fake:
            n = s = {k: 0 for k in e.CAPS}
            def bounds(self, *_):
                return {6: (0, .1), 7: (.7, 1), 8: (0, 1)}
        p = e.decide(Fake(), 100, 100, 600)
        self.assertTrue(p["fallback"])
        self.assertFalse(p["certified"])


class TimeAndEvaluationTests(unittest.TestCase):
    def test_future_outcomes_do_not_change_past_actions(self):
        initial = [6]*200
        a = [8]*30 + [0]*370
        b = [8]*30 + [11]*370
        for method in e.POLICIES:
            with self.subTest(method=method):
                sa = e.simulate(initial, a, method, 100, 60)
                sb = e.simulate(initial, b, method, 100, 60)
                self.assertEqual(sa["actions"][:31], sb["actions"][:31])

    def test_trial_takes_time_and_uses_new_info_on_next_day(self):
        d = [6]*400
        x = e.simulate([6]*200, d, "trial8_30", 100, 60)
        self.assertEqual(x["phase_end"], 30)
        self.assertEqual(x["actions"][:30], [8]*30)
        check = next(c for c in x["checkpoints"] if c["day"] == 30)
        self.assertEqual(check["decision"]["counts"]["8"], [0, 30])
        self.assertEqual(x["actions"][30:], [check["decision"]["choice"]]*370)
        self.assertEqual(x["checkpoints"][0]["next_capacity"], 8)

    def test_adaptive_can_skip_trial_and_frozen_never_changes(self):
        x = e.simulate([5]*200, [5]*400, "adaptive8", 100, 30)
        self.assertEqual(x["phase_end"], 0)
        self.assertEqual(x["actions"], [6]*400)
        y = e.simulate([6]*200, [11]*400, "frozen", 100, 60)
        self.assertEqual(set(y["actions"]), {y["initial_choice"]})

    def test_adaptive_review_early_or_at_max_trial_end(self):
        y = e.simulate([6]*200, [6]*400, "adaptive8", 100, 60)
        self.assertIn(y["phase_end"], (10, 30, 60, 100, 200))
        self.assertLess(y["phase_end"], 400)
        self.assertEqual(y["actions"][:y["phase_end"]], [8]*y["phase_end"])

    def test_oracle_and_gain_decomposition(self):
        h = [0]*8 + [200] + [0]*3
        d = [8]*400
        s = e.simulate([6]*200, d, "trial7_30", 100, 60)
        v = e.evaluate_run(h, d, s, 100, 60)
        self.assertEqual(v["oracle_capacity"], 8)
        self.assertEqual(v["net"], v["gross_value"]-v["cost"])
        self.assertAlmostEqual(v["expected_regret"], 40*sum(8-c for c in s["actions"]))
        self.assertEqual(v["gain_vs_frozen"], v["trial_prefix_gain"]+v["update_suffix_gain"])
        for policy in ("frozen", "hold8"):
            s = e.simulate([6]*200, d, policy, 100, 60)
            v = e.evaluate_run(h, d, s, 100, 60)
            self.assertIsNone(v["update_suffix_gain"])

    def test_paired_paths_and_reproducibility(self):
        data = e.run([1], 12, 1, [60], horizon=30)
        self.assertEqual(data, e.run([1], 12, 1, [60], horizon=30))
        paths = {p["case"]: p for p in data["paths"]}
        self.assertEqual(paths["C02"]["initial_rentals"], paths["C03"]["initial_rentals"])
        self.assertEqual(paths["C03"]["initial_rentals"], paths["C04"]["initial_rentals"])
        self.assertEqual(len(data["runs"]), 4*len(e.POLICIES))
        for case in paths:
            runs = [r for r in data["runs"] if r["case"] == case]
            self.assertEqual(len({r["initial_choice"] for r in runs}), 1)
            self.assertEqual(len({r["historical_net"] for r in runs}), 1)
            self.assertTrue(all(r["expected_regret"] >= -1e-8 for r in runs))
        for r in e.summarize(data["runs"]):
            self.assertEqual(r["mean_cost"], r["mean_bike_days"]*r["unit_cost"])

    def test_cli_artifacts_and_existing_directory_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r"
            cmd = [sys.executable, str(EXPERIMENTS/"experiment012.py"),
                   "--market-seeds", "1", "--costs", "60", "--repeats", "1",
                   "--output", str(out)]
            subprocess.run(cmd, check=True, capture_output=True)
            data = json.loads((out/"result.json").read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "complete")
            self.assertEqual(data["settings"]["horizon"], 400)
            self.assertEqual(len(data["runs"]), 4*len(e.POLICIES))
            self.assertTrue((out/"summary.csv").is_file())
            self.assertTrue((out/"timeline.csv").is_file())
            self.assertEqual(len(data["timeline"]), 4*len(e.POLICIES)*len((0,)+e.REVIEW_DAYS))
            for row in data["timeline"]:
                if row["day"] == 400:
                    self.assertIsNone(row["mean_next6"])
                else:
                    self.assertAlmostEqual(sum(row["mean_next"+str(k)] for k in e.CAPS), 1)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
