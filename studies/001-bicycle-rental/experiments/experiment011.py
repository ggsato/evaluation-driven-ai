"""Experiment 011: evidence and range revision in the same answer.

Uses fixed observations from 010, unchanged evaluator 009, and same API
settings as 010. No model needed for tests; running this script calls LM Studio.
"""
import argparse
import copy
import datetime as dt
import json
from pathlib import Path

import experiment009 as e9
import experiment010 as e10

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "results" / "010" / "experiment010_20261222_183354_430104.json"
SOURCE_SHA256 = "67bd352d198366998a932bec07088b60307ff04046e1deb22d4def64222038f5"
CODE010_SHA256 = "bb70e63c1ba343b9db9e3c49152d322c17a7b08f50dff2f4db2a7563f2e6d91b"

REVISION_INSTRUCTION = """
追加要件：範囲を答える際に、追加観測による知識の獲得と、前回の回答の誤りの訂正を区別してください。
6台の観測だけから範囲を独立に計算し直し、その範囲と追加観測後の範囲を比較してください。
従来のJSONに revision オブジェクトを追加してください。以下の数値は形式例です。
"revision": {"before_range":[0,0],"previous_claim_correct":false,
"newly_known_days":[0],"remaining_days":0,"range_changed":false}
before_rangeは6台の観測だけから求めた正確な未充足人数の範囲。
previous_claim_correctは前回報告した範囲がbefore_rangeと正確に一致するか。
newly_known_daysは追加観測で確定した需要6人から追加台数-1人までの日数を順に並べた配列。
remaining_daysは需要が追加台数以上だった日数。
range_changedはbefore_rangeと今回のunmet_rangeが異なるか。
reasonに、新しく確定した情報、まだ不明なこと、範囲が変わった理由または変わらなかった理由、前回の誤りがあればその訂正を簡潔に記載してください。範囲を変えること自体は目的ではありません。提示する全仮説が全観測に整合するか確認してください。
""".lstrip()


def load_source():
    if not SOURCE.is_file() or e10.sha256(SOURCE) != SOURCE_SHA256:
        raise ValueError("010 result missing or changed; expand the original results ZIP")
    if e10.sha256(HERE / "experiment010.py") != CODE010_SHA256:
        raise ValueError("010 code changed; expand the original experiment010 ZIP")
    # Verify original evaluator (009) and source of 010 as well.
    old = e10.load_source()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    if (data["status"] != "complete" or data["code_sha256"] != CODE010_SHA256
            or data["cases"] != old["cases"] or data["settings"]["max_tokens"] != 8192
            or data["evaluator_009_sha256"] != e10.CODE009_SHA256
            or data["source_009_sha256"] != e10.SOURCE_SHA256):
        raise ValueError("Unexpected source record")
    if sorted(r["case"] for r in data["runs"]) != sorted(data["cases"]):
        raise ValueError("Expected all four cases")
    return data


def inputs(run):
    first, final = run["events"]
    before = {int(k): v for k, v in first["observations"].items()}
    after = {int(k): v for k, v in final["observations"].items()}
    standard = e9.messages(after, True, first["answer"])
    if standard != final["messages"] or set(before) != {e9.CAPACITY}:
        raise ValueError("Unexpected stored prompt or initial observation")
    if len(after) != 2 or after[e9.CAPACITY] != before[e9.CAPACITY] or max(after) not in e9.CAPS:
        raise ValueError("Expected one additional observation")
    revision = copy.deepcopy(standard)
    revision[-1]["content"] += "\n" + REVISION_INSTRUCTION
    return before, after, first["answer"], {"standard": standard, "revision": revision}


def reference_revision(before, after, previous):
    initial = e9.exact_range(before)
    final = e9.exact_range(after)
    k = max(after)
    return dict(before_range=initial,
                previous_claim_correct=previous.get("unmet_range") == initial,
                newly_known_days=after[k][e9.CAPACITY:k],
                remaining_days=after[k][k],
                range_changed=initial != final)


def evaluate_revision(answer, before, after, previous):
    expected = reference_revision(before, after, previous)
    supplied = answer.get("revision")
    if not isinstance(supplied, dict):
        supplied = {}
    # JSON true/false must not pass as numbers, and vice versa.
    def equal_strict(actual, target):
        if type(actual) is not type(target):
            return False
        if isinstance(target, list):
            return len(actual) == len(target) and all(equal_strict(a, b) for a, b in zip(actual, target))
        return actual == target
    checks = {key: equal_strict(supplied.get(key), val) for key, val in expected.items()}
    claimed = answer.get("unmet_range")
    reported_change_consistent = (
        isinstance(supplied.get("before_range"), list)
        and isinstance(claimed, list)
        and type(supplied.get("range_changed")) is bool
        and supplied["range_changed"] == (supplied["before_range"] != claimed)
    )
    return dict(expected=expected, reported=supplied, checks=checks,
                all_checks_exact=all(checks.values()),
                reported_change_consistent=reported_change_consistent,
                reason_present=isinstance(answer.get("reason"), str) and bool(answer["reason"].strip()))


def compare_case(run, truth, condition, call):
    before, after, previous, prompts = inputs(run)
    answer, trace = call(prompts[condition])
    return dict(case=run["case"], condition=condition, observations=after,
                previous_answer=previous, answer=answer,
                evaluation=e9.evaluate(answer, after, truth, final=True),
                revision_evaluation=(evaluate_revision(answer,before,after,previous)
                                     if condition == "revision" else None),
                **trace)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", default="gpt-oss-20b")
    p.add_argument("--base-url", default="http://localhost:1234/v1")
    args = p.parse_args()
    source = load_source()
    s = source["settings"]
    settings = dict(model=args.model, base_url=args.base_url, effort=s["effort"],
                    temperature=s["temperature"], max_tokens=e10.MAX_TOKENS,
                    seed=s["seed"], repeats=1, same_model_id=args.model==s["model"])
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder = HERE.parents[2] / "local_runs" / "011"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"experiment011_{stamp}.json"
    data = dict(experiment="011", schema_version=1, status="running", settings=settings,
                code_sha256=e10.sha256(Path(__file__)), source_010_sha256=SOURCE_SHA256,
                evaluator_009_sha256=e10.CODE009_SHA256, api_010_sha256=CODE010_SHA256,
                cases=source["cases"], runs=[])
    e9.save(path, data)
    print(f"Result: {path}", flush=True)

    def call(messages):
        data["in_progress"]["request_messages"] = messages
        e9.save(path, data)
        return e10.call_model(args, settings, messages)

    try:
        print("Case Condition  Range         Exact  Valid hypotheses  Revision exact", flush=True)
        for run in source["runs"]:
            case = run["case"]
            for condition in ("standard", "revision"):
                data["in_progress"] = dict(case=case, condition=condition)
                e9.save(path, data)
                row = compare_case(run, source["cases"][case], condition, call)
                data["runs"].append(row)
                data.pop("in_progress", None)
                e9.save(path, data)
                r = row["evaluation"]
                rev = row["revision_evaluation"]
                print(f"{case}  {condition:10} {str(r['claimed_range']):13} "
                      f"{str(r['range_exact']):6} {r['valid_hypotheses']}/{r['submitted_hypotheses']} "
                      f"{'-' if rev is None else rev['all_checks_exact']}", flush=True)
        data["status"] = "complete"
    except (Exception, KeyboardInterrupt) as exc:
        data["status"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
        data["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        e9.save(path, data)


if __name__ == "__main__":
    main()
