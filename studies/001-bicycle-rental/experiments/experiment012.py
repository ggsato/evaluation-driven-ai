"""Experiment 012: evaluate actions that operate a business and gather evidence.

Offline, Python 3.10+. No AI. M1's market generator is reused unchanged.
The evaluator sees demand; the policy sees only past capacity and rentals.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import statistics

import experiment009 as m1

CAPS = (6, 7, 8)
INITIAL_DAYS = 200
HORIZON = 400
MAX_TRIAL_DAYS = 200
REVIEW_DAYS = (10, 30, 60, 100, 200, 400)
TRIAL_DAYS = (10, 30, 60, 200)
ALPHA = 0.05
VALUE = 100
POLICIES = ("hold6", "hold7", "hold8", "frozen") + tuple(
    f"trial{c}_{d}" for c in (7, 8) for d in TRIAL_DAYS
) + ("adaptive7", "adaptive8")


def rentals(hist, capacity):
    return sum(min(d, capacity) * n for d, n in enumerate(hist))


def static_reference(hist, value, cost):
    """M1 finite population, not a future prediction.

    Each observation alternative is independent, never sequential.
    Only the highest observed capacity histogram is needed for lower caps.
    """
    out = []
    for observed_cap in CAPS:
        obs = m1.observe(hist, observed_cap)
        # Endpoint histograms consistent with observation (M1 assumption).
        low, high = (obs + [0] * (m1.MAX_DEMAND - observed_cap),
                     obs[:-1] + [0] * (m1.MAX_DEMAND - observed_cap) + [obs[-1]])
        base = rentals(low, 6)
        choices = {}
        for c in CAPS:
            limits = [rentals(h, c) - base for h in (low, high)]
            choices[str(c)] = dict(
                extra_rentals=limits,
                incremental_value=[value * n - cost * (c - 6) * sum(hist)
                                   for n in limits])
        out.append(dict(observed_capacity=observed_cap, observation=obs,
                        unmet_range=m1.exact_range({observed_cap: obs}),
                        choices=choices))
    return out


def demand_path(hist, indices):
    """Uniform integer draws from the hidden 200-day histogram."""
    population = [d for d, n in enumerate(hist) for _ in range(n)]
    if len(population) != INITIAL_DAYS:
        raise ValueError("Expected a 200-day source histogram")
    return [population[i] for i in indices]


class Evidence:
    """Only observable (capacity, rental count), counted by threshold.

    A day with capacity >= k reveals whether demand reached k.
    Lower-cap days are excluded for k (even if some negatives are knowable).
    Days are selected before observing that day's outcome.
    """
    def __init__(self):
        self.n = {k: 0 for k in CAPS}
        self.s = {k: 0 for k in CAPS}

    def add(self, capacity, rental):
        if type(capacity) is not int or capacity not in CAPS:
            raise ValueError("Invalid capacity")
        if type(rental) is not int or not 0 <= rental <= capacity:
            raise ValueError("Invalid rental observation")
        for k in CAPS:
            if capacity >= k:
                self.n[k] += 1
                self.s[k] += int(rental >= k)

    def bounds(self, max_days, alpha=ALPHA):
        """Simultaneous conservative Hoeffding intervals for all sample counts.

        Union bound over 3 thresholds and up to max_days sample counts;
        valid under the experiment's stationary independent daily draws
        and non-anticipating capacity choices. Not a posterior distribution.
        """
        if max_days < max(self.n.values()) or not 0 < alpha < 1:
            raise ValueError("Invalid confidence budget")
        intervals = {}
        for k in CAPS:
            n = self.n[k]
            if n == 0:
                intervals[k] = (0.0, 1.0)
            else:
                p = self.s[k] / n
                rad = math.sqrt(math.log(2 * len(CAPS) * max_days / alpha) / (2 * n))
                intervals[k] = (max(0.0, p - rad), min(1.0, p + rad))
        return intervals


def vertices(intervals):
    """Feasible (p7,p8) polygon, p8 <= p7 <= p6.

    p6 can be eliminated by restricting p7 to its upper bound.
    """
    l7, u7 = intervals[7]
    l8, u8 = intervals[8]
    u7 = min(u7, intervals[6][1])
    u8 = min(u8, u7)
    if l7 > u7 or l8 > u8:
        return []
    points = [(x, y) for x in (l7, u7) for y in (l8, u8) if y <= x]
    for x in (max(l7, l8), min(u7, u8)):
        if l7 <= x <= u7 and l8 <= x <= u8:
            points.append((x, x))
    return sorted(set(points))


def incremental_daily(p7, p8, value, cost):
    return {6: 0.0, 7: value * p7 - cost,
            8: value * (p7 + p8) - 2 * cost}


def decide(evidence, value, cost, max_days, alpha=ALPHA):
    intervals = evidence.bounds(max_days, alpha)
    points = vertices(intervals)
    fallback = not points
    if fallback:
        # Statistical intervals can conflict; do not manufacture certainty.
        points = [(0., 0.), (1., 0.), (1., 1.)]
    profiles = [incremental_daily(*point, value, cost) for point in points]
    worst = {c: max(max(p.values()) - p[c] for p in profiles) for c in CAPS}
    chosen = min(CAPS, key=lambda c: (round(worst[c], 10), c))
    return dict(
        counts={str(k): [evidence.s[k], evidence.n[k]] for k in CAPS},
        probability_intervals={str(k): list(intervals[k]) for k in CAPS},
        feasible_vertices=[list(p) for p in points],
        fallback=fallback,
        incremental_value_bounds={str(c): [min(p[c] for p in profiles),
                                          max(p[c] for p in profiles)] for c in CAPS},
        worst_regret_per_day={str(c): worst[c] for c in CAPS},
        choice=chosen, certified=not fallback and worst[chosen] <= 1e-9)


def trial_spec(name):
    if name.startswith("trial"):
        a, days = name.split("_")
        return int(a[-1]), int(days), False
    if name.startswith("adaptive"):
        return int(name[-1]), MAX_TRIAL_DAYS, True
    return None


def simulate(initial_rentals, demand, policy, value, cost):
    """One forward-only run. Demand is never passed to decide().

    The number of days in demand is the known evaluation horizon;
    the default experiment always uses HORIZON. At each day, action is
    determined before the evaluator computes that day's rental observation.
    """
    if policy not in POLICIES or not demand or len(demand) > HORIZON:
        raise ValueError("Invalid policy/horizon")
    if value <= 0 or cost < 0:
        raise ValueError("Invalid value/cost")
    if len(initial_rentals) != INITIAL_DAYS:
        raise ValueError("Expected 200 historical observations")
    e = Evidence()
    for r in initial_rentals:
        e.add(6, r)
    budget = INITIAL_DAYS + HORIZON
    initial = decide(e, value, cost, budget)
    frozen = initial["choice"]
    checkpoints = [dict(day=0, decision=initial)]
    prior = decide(Evidence(), value, cost, budget)
    spec = trial_spec(policy)
    phase_end = 0
    committed = True
    if spec:
        trial, length, adaptive = spec
        # Adaptive trial may be unnecessary *before* taking the action.
        if adaptive and initial["certified"]:
            capacity = frozen
        else:
            capacity = trial
            committed = False
            phase_end = None
    else:
        capacity = frozen if policy == "frozen" else int(policy[-1])
    checkpoints[0]["next_capacity"] = capacity
    actions = []
    observed = []
    for day in range(1, len(demand) + 1):
        actions.append(capacity)
        r = min(demand[day - 1], capacity)
        observed.append(r)
        e.add(capacity, r)
        scheduled = (day in REVIEW_DAYS or day == len(demand)
                     or (spec and day == length))
        if scheduled:
            assessment = decide(e, value, cost, budget)
            if not committed and (
                day >= length or (adaptive and assessment["certified"])
                or day == len(demand)
            ):
                # This choice is for the NEXT day, never this day.
                committed = True
                phase_end = day
                capacity = assessment["choice"]
            checkpoints.append(dict(day=day, decision=assessment,
                                    next_capacity=capacity if day < len(demand) else None))
    # If a smoke horizon ends before trial is complete, no later benefit is credited.
    assert phase_end is not None
    return dict(policy=policy, initial_choice=frozen, before_initial_observation=prior,
                historical_net=value*sum(initial_rentals)-cost*6*INITIAL_DAYS, actions=actions,
                observed_rentals=observed, phase_end=phase_end, checkpoints=checkpoints)


def net(demand, actions, value, cost):
    if len(demand) != len(actions):
        raise ValueError("Action horizon mismatch")
    counts = sum(min(d, a) for d, a in zip(demand, actions))
    days = sum(actions)
    return dict(rentals=counts, bike_days=days, gross_value=value * counts,
                cost=cost * days, net=value * counts - cost * days)


def evaluate_run(hist, demand, simulation, value, cost):
    """Independent evaluator: true law and demand path are available here."""
    actions = simulation["actions"]
    if len(actions) != len(demand):
        raise ValueError("Action horizon mismatch")
    observed = simulation["observed_rentals"]
    if observed != [min(d, a) for d, a in zip(demand, actions)]:
        raise ValueError("Observation mismatch")
    result = net(demand, actions, value, cost)
    population_days = sum(hist)
    population_net = {c: value*rentals(hist, c)-cost*c*population_days for c in CAPS}
    oracle = min(CAPS, key=lambda c: (-population_net[c], c))
    loss = sum(population_net[oracle]-population_net[a] for a in actions)/population_days
    frozen = [simulation["initial_choice"]] * len(demand)
    t = simulation["phase_end"]
    prefix_frozen_suffix = actions[:t] + frozen[t:]
    # Exact paired decomposition, no credit for knowledge after horizon.
    prefix_gain = net(demand[:t], actions[:t], value, cost)["net"] - net(
        demand[:t], frozen[:t], value, cost)["net"]
    suffix_gain = net(demand[t:], actions[t:], value, cost)["net"] - net(
        demand[t:], frozen[t:], value, cost)["net"]
    total_gain = result["net"] - net(demand, frozen, value, cost)["net"]
    if prefix_gain + suffix_gain != total_gain:
        raise AssertionError("Gain decomposition failed")
    # Suffix gain is a value-of-update contrast only for trial policies.
    # For fixed-capacity controls, the total gap is an action contrast.
    spec = trial_spec(simulation["policy"])
    if spec:
        knowledge_gain = result["net"] - net(demand, prefix_frozen_suffix, value, cost)["net"]
        if knowledge_gain != suffix_gain:
            raise AssertionError("Matched-prefix comparison failed")
    else:
        knowledge_gain = None
    end_assessment = next(x["decision"] for x in simulation["checkpoints"] if x["day"] == t)
    return dict(**result, oracle_capacity=oracle,
                phase_end_certified=end_assessment["certified"] if spec else None,
                phase_end_worst_regret_per_day=end_assessment["worst_regret_per_day"][str(end_assessment["choice"])] if spec else None,
                oracle_expected_daily_net=population_net[oracle]/population_days,
                expected_regret=loss,
                realized_gap_to_oracle=net(demand, [oracle]*len(demand), value, cost)["net"] - result["net"],
                gain_vs_frozen=total_gain, trial_prefix_gain=prefix_gain if spec else None,
                update_suffix_gain=knowledge_gain,
                final_decision_worst_regret_per_day=simulation["checkpoints"][-1]["decision"][
                    "worst_regret_per_day"][str(simulation["checkpoints"][-1]["decision"]["choice"])],
                final_certified=simulation["checkpoints"][-1]["decision"]["certified"])


def run(market_seeds, path_seed, repeats, costs, value=VALUE, horizon=HORIZON):
    if not (repeats >= 1 and 1 <= horizon <= HORIZON and value > 0
            and market_seeds and costs and all(c >= 0 for c in costs)):
        raise ValueError("Invalid experiment settings")
    static, paths, runs = [], [], []
    for market_seed in market_seeds:
        markets = m1.markets(market_seed)
        for case, hist in markets.items():
            for cost in costs:
                static.append(dict(market_seed=market_seed, case=case, cost=cost,
                                   truth_histogram=hist, observations=static_reference(hist, value, cost)))
        for rep in range(repeats):
            # Same random ranks across cases and all methods/costs; separate
            # generator from the M1 market generator. Future ranks are new.
            rng = random.Random(f"012:{path_seed}:{market_seed}:{rep}")
            indices = [rng.randrange(INITIAL_DAYS) for _ in range(INITIAL_DAYS + horizon)]
            for case, hist in markets.items():
                d = demand_path(hist, indices)
                initial, future = [min(v, 6) for v in d[:INITIAL_DAYS]], d[INITIAL_DAYS:]
                path_id = f"{market_seed}/{case}/{rep}"
                paths.append(dict(path_id=path_id, market_seed=market_seed, case=case,
                                  repeat=rep, initial_rentals=initial, future_demand_evaluator_only=future,
                                  initial_saturation=sum(r == 6 for r in initial),
                                  initial_rental_count=sum(initial), initial_bike_days=6*INITIAL_DAYS))
                for cost in costs:
                    for policy in POLICIES:
                        sim = simulate(initial, future, policy, value, cost)
                        ev = evaluate_run(hist, future, sim, value, cost)
                        runs.append(dict(path_id=path_id, market_seed=market_seed, case=case,
                                         repeat=rep, unit_cost=cost, **sim, **ev))
    return dict(static_reference=static, paths=paths, runs=runs)


def summarize(runs):
    groups = {}
    for r in runs:
        groups.setdefault((r["case"], r["unit_cost"], r["policy"]), []).append(r)
    rows = []
    for (case, cost, policy), items in groups.items():
        row = dict(case=case, unit_cost=cost, policy=policy, n=len(items))
        for key in ("rentals", "bike_days", "gross_value", "cost", "net", "historical_net", "expected_regret",
                    "realized_gap_to_oracle", "gain_vs_frozen", "trial_prefix_gain",
                    "update_suffix_gain", "phase_end", "phase_end_certified", "phase_end_worst_regret_per_day",
                    "final_decision_worst_regret_per_day",
                    "final_certified"):
            values = [x[key] for x in items if x[key] is not None]
            row[f"mean_{key}"] = statistics.fmean(values) if values else None
        row["min_gain_vs_frozen"] = min(x["gain_vs_frozen"] for x in items)
        row["max_gain_vs_frozen"] = max(x["gain_vs_frozen"] for x in items)
        rows.append(row)
    return rows


def summarize_timeline(runs, value):
    """Time-aligned descriptive summaries; never used by the policy."""
    groups = {}
    for r in runs:
        for c in r["checkpoints"]:
            day, d = c["day"], c["decision"]
            key = (r["case"], r["unit_cost"], r["policy"], day)
            lo7, hi7 = d["probability_intervals"]["7"]
            lo8, hi8 = d["probability_intervals"]["8"]
            next_cap = c["next_capacity"]
            groups.setdefault(key, []).append(dict(
                cumulative_net=value*sum(r["observed_rentals"][:day])
                    - r["unit_cost"]*sum(r["actions"][:day]),
                samples_7=d["counts"]["7"][1], samples_8=d["counts"]["8"][1],
                interval_width_7=hi7-lo7, interval_width_8=hi8-lo8,
                worst_regret_per_day=d["worst_regret_per_day"][str(d["choice"])],
                certified=d["certified"], fallback=d["fallback"],
                next6=None if next_cap is None else int(next_cap == 6),
                next7=None if next_cap is None else int(next_cap == 7),
                next8=None if next_cap is None else int(next_cap == 8)))
    rows = []
    for (case, cost, policy, day), items in groups.items():
        row = dict(case=case, unit_cost=cost, policy=policy, day=day, n=len(items))
        for k in items[0]:
            vs = [x[k] for x in items if x[k] is not None]
            row["mean_"+k] = statistics.fmean(vs) if vs else None
        rows.append(row)
    return rows


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--market-seeds", type=int, nargs="+", default=[20261222, 20261223, 20261224])
    p.add_argument("--path-seed", type=int, default=12001)
    p.add_argument("--repeats", type=int, default=10)
    p.add_argument("--costs", type=int, nargs="+", default=[30, 60, 90])
    p.add_argument("--value", type=int, default=VALUE)
    p.add_argument("--output", type=Path, help="New output directory (must not exist)")
    args = p.parse_args()
    if (args.repeats < 1 or args.value <= 0 or any(c < 0 for c in args.costs)
            or len(set(args.market_seeds)) != len(args.market_seeds)
            or len(set(args.costs)) != len(args.costs)):
        p.error("Positive repeats/value, nonnegative costs, unique seeds/costs required")
    here = Path(__file__).resolve()
    output = args.output or here.parents[3] / "local_runs" / "012" / dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output.mkdir(parents=True, exist_ok=False)
    data = dict(experiment="012", schema_version=1, status="running",
                started_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                python=platform.python_version(),
                source_sha256={x.name: hashlib.sha256(x.read_bytes()).hexdigest()
                               for x in (here, Path(m1.__file__))},
                settings=dict(market_seeds=args.market_seeds, path_seed=args.path_seed,
                              repeats=args.repeats, costs=args.costs, value=args.value,
                              initial_days=INITIAL_DAYS, horizon=HORIZON,
                              review_days=REVIEW_DAYS, max_trial_days=MAX_TRIAL_DAYS, alpha=ALPHA, policies=POLICIES))
    result_file = output / "result.json"
    def save():
        temp = output / "result.tmp"
        temp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n", encoding="utf-8")
        temp.replace(result_file)
    save()
    try:
        data.update(run(args.market_seeds, args.path_seed, args.repeats, args.costs, args.value))
        rows = summarize(data["runs"])
        timeline = summarize_timeline(data["runs"], args.value)
        write_csv(output / "summary.csv", rows)
        write_csv(output / "timeline.csv", timeline)
        data["summary"] = rows
        data["timeline"] = timeline
        data["status"] = "complete"
        print(f"Completed {len(data['runs'])} policy runs; {len(rows)} summary rows.")
    except (Exception, KeyboardInterrupt) as exc:
        data["status"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
        data["error"] = type(exc).__name__ + ": " + str(exc)
        raise
    finally:
        data["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        save()
    print(f"Results: {output}")


if __name__ == "__main__":
    main()
