"""Experiment 009: learn unmet demand from one additional observation.

Python 3.10+, standard library only. Baseline is offline; AI is opt-in.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import random
import time
import urllib.request

CAPACITY, MAX_DEMAND, DAYS = 6, 11, 200
CAPS = (7, 8)
T01 = [0, 1, 2, 6, 11, 18, 162]
SCHEMA_VERSION = 1


def observe(hist, capacity):
    """Demand histogram -> rental histogram (last bin is censored)."""
    return list(hist[:capacity]) + [sum(hist[capacity:])]


def markets(seed):
    rng = random.Random(seed)
    # Market C01: capacity never reached; others share exactly T01.
    no_limit = [0, 2, 8, 30, 60, 100] + [0] * 6
    none = T01 + [0] * 5
    mixed = T01[:6] + [0] * 6
    high = T01[:6] + [0] * 6
    for _ in range(T01[-1]):
        mixed[rng.randint(6, 11)] += 1
        high[rng.randint(8, 11)] += 1
    return dict(zip(("C01", "C02", "C03", "C04"), (no_limit, none, mixed, high)))


def rental_total(obs):
    return sum(i * n for i, n in enumerate(obs))


def witnesses(observations):
    """Exact endpoint histograms consistent with nested observations."""
    k = max(observations)
    obs = observations[k]
    low = obs + [0] * (MAX_DEMAND - k)
    high = obs[:-1] + [0] * (MAX_DEMAND - k) + [obs[-1]]
    # Same latent population is observed each time; reject inconsistent data.
    for hist in (low, high):
        if any(observe(hist, cap) != v for cap, v in observations.items()):
            raise ValueError("Observations are inconsistent")
    return [low] if low == high else [low, high]


def unmet(hist):
    return sum(max(0, d - CAPACITY) * n for d, n in enumerate(hist))


def exact_range(observations):
    h = witnesses(observations)
    return [unmet(h[0]), unmet(h[-1])]


def width(bounds):
    return bounds[1] - bounds[0]


def baseline_answer(observations, action=None):
    return dict(hypotheses=witnesses(observations),
                unmet_range=exact_range(observations), next_capacity=action,
                reason="Exact endpoint distributions from the observed histogram.")


def no_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"Duplicate JSON key: {k}")
        out[k] = v
    return out


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def parse_answer(raw):
    if not isinstance(raw, str):
        return {}, "Response content is not a string"
    raw = raw.strip()
    if raw.startswith("```") and raw.endswith("```"):
        lines = raw.splitlines()
        if lines[0] in ("```json", "```") and lines[-1] == "```":
            raw = "\n".join(lines[1:-1])
    try:
        value = json.loads(raw, object_pairs_hook=no_duplicates,
                           parse_constant=reject_constant)
        if not isinstance(value, dict):
            raise ValueError("Expected JSON object")
        return value, None
    except (ValueError, TypeError) as exc:
        return {}, str(exc)


def evaluate(answer, observations, truth, final=False):
    expected = exact_range(observations)
    actual = unmet(truth)
    hs = answer.get("hypotheses")
    format_ok = isinstance(hs, list) and 1 <= len(hs) <= 3
    valid = []
    if isinstance(hs, list) and format_ok:
        for h in hs:
            valid.append(isinstance(h, list) and len(h) == MAX_DEMAND + 1
                         and all(type(n) is int and n >= 0 for n in h)
                         and sum(h) == DAYS
                         and all(observe(h, k) == v for k, v in observations.items()))
    valid_hs = [h for h, ok in zip(hs, valid) if ok] if format_ok else []
    bounds = answer.get("unmet_range")
    bounds_valid = (isinstance(bounds, list) and len(bounds) == 2
                    and all(type(v) is int for v in bounds)
                    and 0 <= bounds[0] <= bounds[1] <= DAYS * (MAX_DEMAND - CAPACITY))
    action = answer.get("next_capacity")
    action_valid = ("next_capacity" in answer and
                    (action is None or (not final and type(action) is int and action in CAPS)))
    return dict(hypotheses_format_ok=format_ok, valid_hypotheses=sum(valid),
                submitted_hypotheses=len(hs) if isinstance(hs, list) else None,
                hypothesis_validity=valid,
                distinct_valid_hypotheses=len(set(tuple(h) for h in valid_hs)),
                hypothesis_unmet_span=([min(map(unmet, valid_hs)), max(map(unmet, valid_hs))]
                                       if valid_hs else None),
                exact_unmet_range=expected,
                claimed_range=bounds if bounds_valid else None,
                range_contains_truth=bounds_valid and bounds[0] <= actual <= bounds[1],
                range_covers_all_possibilities=bounds_valid and
                    bounds[0] <= expected[0] and bounds[1] >= expected[1],
                range_exact=bounds_valid and bounds == expected,
                action_valid=action_valid)


SYSTEM = """あなたはレンタル自転車市場の分析担当者です。
観測から分かることと仮説を区別してください。観測に整合する仮説を考え、
追加観測によって未知を減らせるかを考えてください。正解を知っているとは仮定しないでください。
JSONオブジェクトのみを返してください。"""


def messages(observations, final, previous=None):
    # Only the observed data, experiment rules, and output schema are sent.
    task = (
        "一地点・200日間。日ごとの利用希望者は0〜11人。返却・補充なし。"
        "貸出件数=min(需要,設置台数)。台数を変えても同じ200日間の需要を再現すると仮定します。\n"
        "観測された貸出件数別日数（0件から順、キーは設置台数）: "
        + json.dumps(observations, ensure_ascii=False) + "\n"
        "6台で借りられなかった延べ人数（200日間）について、"
        "観測と整合する仮説を1〜3件、全ての可能性を含む出来るだけ厳密な上下限を提案してください。"
        "仮説は需要0〜11人それぞれの日数（長さ12の整数配列）です。"
        "追加観測は一度だけ、7台または8台で同じ200日を再観測できます。"
        "規模は(台数-6)×200 自転車・日です。不要と判断したら観測しなくても構いません。\n"
        + ("すでに追加観測済みのため、next_capacityはnullとしてください。\n"
           if final else "next_capacityは7, 8, nullのいずれかを選んでください。\n")
        + '出力形式: {"hypotheses":[[0,0,0,0,0,0,0,0,0,0,0,0]],'
          '"unmet_range":[0,0],"next_capacity":null,"reason":"理由"}\n'
          "上の数値は形式例であり、観測に合わせて求めてください。"
    )
    if previous is not None:
        task += "\n前回のあなたの回答: " + json.dumps(previous, ensure_ascii=False)
        task += "\n今回の観測結果に基づき、仮説と範囲を見直してください。"
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task}]


def online_answer(args, observations, final, previous=None):
    msg = messages(observations, final, previous)
    payload = dict(model=args.model, messages=msg, reasoning_effort=args.effort,
                   temperature=args.temperature, max_tokens=4096, stream=False)
    req = urllib.request.Request(args.base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("LM_STUDIO_API_KEY", "lm-studio")})
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=600) as response:
        data = json.load(response)
    choice = data["choices"][0]
    raw = choice["message"].get("content") or ""
    answer, error = parse_answer(raw)
    return answer, dict(messages=msg, raw=raw, parse_error=error,
        usage=data.get("usage"), finish_reason=choice.get("finish_reason"),
        elapsed_seconds=round(time.perf_counter()-start, 3))


def run_case(truth, method, ai=None, checkpoint=None):
    observations = {CAPACITY: observe(truth, CAPACITY)}
    initial = exact_range(observations)
    events = []
    if method == "ai":
        answer, trace = ai(observations, False, None)
    else:
        action = ({"observe_only": None, "trial7": 7, "math": 8}[method]
                  if width(initial) else None)
        answer, trace = baseline_answer(observations, action), {}
    before = evaluate(answer, observations, truth)
    events.append(dict(observations=dict(observations), answer=answer, evaluation=before, **trace))
    if checkpoint:
        checkpoint(events)
    action = answer.get("next_capacity") if before["action_valid"] else None
    if action is not None:
        observations[action] = observe(truth, action)
        if method == "ai":
            answer, trace = ai(observations, True, answer)
        else:
            answer, trace = baseline_answer(observations), {}
        after = evaluate(answer, observations, truth, final=True)
        events.append(dict(observations=dict(observations), answer=answer, evaluation=after, **trace))
    else:
        after = before
    if checkpoint:
        checkpoint(events)
    final = exact_range(observations)
    return dict(method=method, events=events, selected_capacity=action,
                extra_bike_days=(action-CAPACITY)*DAYS if action else 0,
                initial_range=initial, final_range=final,
                width_reduction=width(initial)-width(final),
                final_claim_exact=after["range_exact"],
                final_claim_covers_all=after["range_covers_all_possibilities"],
                final_claim_contains_truth=after["range_contains_truth"],
                actions_valid=all(e["evaluation"]["action_valid"] for e in events))


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ai", action="store_true", help="also run comparison via local model")
    p.add_argument("--seed", type=int, default=20261222)
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--case", choices=("C01", "C02", "C03", "C04"), help="optional single-case smoke test")
    p.add_argument("--model", default="gpt-oss-20b")
    p.add_argument("--base-url", default="http://localhost:1234/v1")
    p.add_argument("--effort", choices=("low", "medium", "high"), default="low")
    p.add_argument("--temperature", type=float, default=0.3)
    args = p.parse_args()
    if args.repeats < 1 or not 0 <= args.temperature <= 2:
        p.error("repeats >= 1 and temperature in [0, 2] required")
    # Default output under repository's existing ignored local_runs directory.
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder = Path(__file__).resolve().parents[3] / "local_runs" / "009"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"experiment009_{stamp}.json"
    cases = markets(args.seed)
    if args.case:
        cases = {args.case: cases[args.case]}
    data = dict(experiment="009", schema_version=SCHEMA_VERSION, status="running",
                settings=vars(args), code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                cases=cases, runs=[])
    save(path, data)
    print(f"Result: {path}", flush=True)
    print("Case Rep Method        Initial        Final          Narrowed  Bike-days  Exact claim", flush=True)
    try:
        for case, truth in data["cases"].items():
            for rep in range(1, args.repeats+1):
                methods = ["observe_only", "trial7", "math"] + (["ai"] if args.ai else [])
                for method in methods:
                    def checkpoint(events):
                        data["in_progress"] = dict(case=case, repeat=rep, method=method, events=events)
                        save(path, data)
                    data["in_progress"] = dict(case=case, repeat=rep, method=method, events=[])
                    save(path, data)
                    run = run_case(truth, method,
                        lambda obs, final, previous: online_answer(args, obs, final, previous), checkpoint)
                    data["runs"].append(dict(case=case, repeat=rep, **run))
                    data.pop("in_progress", None)
                    save(path, data)
                    print(f"{case} {rep:3} {method:13} {str(run['initial_range']):14}"
                          f" {str(run['final_range']):14} {run['width_reduction']:8}"
                          f" {run['extra_bike_days']:10} {run['final_claim_exact']}", flush=True)
        data["status"] = "complete"
    except (Exception, KeyboardInterrupt) as exc:
        data["status"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
        data["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        save(path, data)


if __name__ == "__main__":
    main()
