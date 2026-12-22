"""Experiment 010: distinguish output truncation from failure to use observations.

Reuses Experiment 009's fixed markets, task, and evaluator without modification.
Python 3.10+, standard library; all model calls are explicit live runs.
"""
import argparse
import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.request

import experiment009 as e9

MAX_TOKENS = 8192
HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "results" / "009" / "experiment009_20261222_181950_994315.json"
SOURCE_SHA256 = "3888cabd7ca606e6b7da18b01e4aa0f00dac8b100ffbf66e683fad17fa504ffc"
CODE009_SHA256 = "04ba297c001bdab294dac2f5906a92e173f4af70eb5857851f69ad605b303e9d"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_source():
    if not SOURCE.is_file() or sha256(SOURCE) != SOURCE_SHA256:
        raise ValueError("Experiment 009 result missing or changed; expand the original results ZIP")
    if sha256(HERE / "experiment009.py") != CODE009_SHA256:
        raise ValueError("Experiment 009 code changed; expand the original M1 experiment009 ZIP")
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    if data["status"] != "complete" or data["code_sha256"] != CODE009_SHA256:
        raise ValueError("Unexpected source record")
    if data["cases"] != e9.markets(data["settings"]["seed"]):
        raise ValueError("Source cases differ")
    return data


def c03_inputs(source):
    c03 = next(row for row in source["runs"] if row["case"] == "C03" and row["method"] == "ai")
    before, after = c03["events"]
    obs = {int(k): v for k, v in after["observations"].items()}
    with_previous = e9.messages(obs, True, before["answer"])
    if with_previous != after["messages"]:
        raise ValueError("Stored C03 prompt differs from 009 prompt builder")
    # Remove exactly the earlier-answer line. Keep the revision instruction.
    without_previous = copy.deepcopy(with_previous)
    lines = without_previous[-1]["content"].splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith("前回のあなたの回答: ")]
    if len(lines) != len(kept) + 1:
        raise ValueError("Previous-answer line not uniquely present")
    without_previous[-1]["content"] = "".join(kept)
    interview = copy.deepcopy(with_previous) + [
        {"role": "assistant", "content": after["raw"]},
        {"role": "user", "content":
            "直前のassistantの回答は、以前実際に生成された回答の記録です。"
            "この回答を第三者として検討してください。回答が6台と7台での観測をそれぞれ反映しているか、"
            "以前の回答と追加観測を照合し、どの情報が使われていなかったか、"
            "なぜそのような回答になったと考えられるかを、文章と観測データに基づき説明してください。"
            "実際の生成時の内部状態は分かりません。原因を確定できない場合は不明とし、"
            "考えられる要因は仮説と明記してください。最後に、すべての観測に整合する修正回答を提示してください。\n"
            'JSON形式: {"explanation":"観測と回答の照合、失敗理由についての見立て",'
            '"uncertainty":"原因として分からないこと",'
            '"corrected_answer":{"hypotheses":[[0,0,0,0,0,0,0,0,0,0,0,0]],'
            '"unmet_range":[0,0],"next_capacity":null,"reason":"修正の根拠"}}\n'
            "数値は形式例です。実際の観測に合わせて求めてください。"}
    ]
    return obs, {"with_previous": with_previous,
                 "without_previous": without_previous, "interview": interview}


def call_model(args, settings, messages):
    payload = dict(model=args.model, messages=messages,
                   reasoning_effort=settings["effort"],
                   temperature=settings["temperature"],
                   max_tokens=MAX_TOKENS, stream=False)
    req = urllib.request.Request(args.base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("LM_STUDIO_API_KEY", "lm-studio")})
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=600) as response:
        data = json.load(response)
    choice = data["choices"][0]
    raw = choice["message"].get("content") or ""
    answer, error = e9.parse_answer(raw)
    return answer, dict(messages=messages, raw=raw, parse_error=error,
                        usage=data.get("usage"), finish_reason=choice.get("finish_reason"),
                        elapsed_seconds=round(time.perf_counter()-start, 3),
                        response_model=data.get("model"))


def diagnose(source, condition, call):
    obs, prompts = c03_inputs(source)
    answer, trace = call(prompts[condition])
    corrected = answer
    if condition == "interview":
        corrected = answer.get("corrected_answer", {})
        if not isinstance(corrected, dict):
            corrected = {}
    return dict(condition=condition, observations=obs, answer=answer,
                evaluation=e9.evaluate(corrected, obs, source["cases"]["C03"], final=True),
                **trace)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("all", "rerun", "diagnose"), default="all")
    p.add_argument("--model", default="gpt-oss-20b")
    p.add_argument("--base-url", default="http://localhost:1234/v1")
    args = p.parse_args()
    source = load_source()
    setting = source["settings"]
    # Persist effective settings with output. No API credential is recorded.
    settings = dict(model=args.model, base_url=args.base_url, mode=args.mode,
                    effort=setting["effort"], temperature=setting["temperature"],
                    max_tokens=MAX_TOKENS, seed=setting["seed"], repeats=1,
                    same_model_id=args.model == setting["model"])
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder = HERE.parents[2] / "local_runs" / "010"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"experiment010_{stamp}.json"
    data = dict(experiment="010", schema_version=1, status="running",
                settings=settings, code_sha256=sha256(Path(__file__)),
                source_009_sha256=SOURCE_SHA256, evaluator_009_sha256=CODE009_SHA256,
                cases=source["cases"], runs=[], diagnostics=[])
    e9.save(path, data)
    print(f"Result: {path}", flush=True)

    def call(messages):
        # Save the actual input before each HTTP request, including on failure.
        data["in_progress"]["request_messages"] = messages
        e9.save(path, data)
        return call_model(args, settings, messages)

    try:
        if args.mode in ("all", "rerun"):
            print("Case Initial       Final         Capacity Exact claim Completed/Calls", flush=True)
            for case, truth in data["cases"].items():
                data["in_progress"] = dict(stage="rerun", case=case, events=[])
                e9.save(path, data)

                def checkpoint(events):
                    data["in_progress"]["events"] = events
                    data["in_progress"].pop("request_messages", None)
                    e9.save(path, data)

                def ai(obs, final, previous):
                    return call(e9.messages(obs, final, previous))

                run = e9.run_case(truth, "ai", ai, checkpoint)
                data["runs"].append(dict(case=case, repeat=1, **run))
                data.pop("in_progress", None)
                e9.save(path, data)
                valid_json = sum(event["parse_error"] is None for event in run["events"])
                print(f"{case}  {str(run['initial_range']):13} {str(run['final_range']):13}"
                      f" {str(run['selected_capacity']):8} {str(run['final_claim_exact']):11}"
                      f" {valid_json}/{len(run['events'])}", flush=True)
        if args.mode in ("all", "diagnose"):
            # Evaluate the two fixed-input conditions independently, then interview.
            for condition in ("with_previous", "without_previous", "interview"):
                print(f"C03 diagnosis: {condition}", flush=True)
                data["in_progress"] = dict(stage="diagnose", case="C03", condition=condition)
                e9.save(path, data)
                row = diagnose(source, condition, call)
                data["diagnostics"].append(row)
                data.pop("in_progress", None)
                e9.save(path, data)
                r = row["evaluation"]
                print(f"  finish={row['finish_reason']}; range={r['claimed_range']};"
                      f" exact={r['range_exact']};"
                      f" valid hypotheses={r['valid_hypotheses']}/{r['submitted_hypotheses']}", flush=True)
                if condition == "interview":
                    # Show the actual response, not a generated summary.
                    print(row["raw"], flush=True)
        data["status"] = "complete"
    except (Exception, KeyboardInterrupt) as exc:
        data["status"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
        data["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        e9.save(path, data)


if __name__ == "__main__":
    main()
