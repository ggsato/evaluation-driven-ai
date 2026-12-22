"""Explore demand hypotheses, score AI submissions, or replay recorded evaluations.

Uses the fixed evaluators from experiments 007 and 008.
No model server, GEPA, other third-party dependencies, or network calls.
"""
import argparse
import copy
import hashlib
import json
import statistics
from pathlib import Path

import experiment007 as e7
import experiment008 as e8

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ARCHIVE = STUDY / "results" / "prior"
RECORD_007 = ARCHIVE / "007" / "experiment007_20261221_195917_257580.json"
RECORD_008 = ARCHIVE / "008" / "experiment008_20261221_201356_301031.json"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def cases_by_id():
    return {c["id"]: c for cases in e8.datasets().values() for c in cases}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_archive():
    manifest = read_json(ARCHIVE / "manifest.json")
    for entry in manifest["files"]:
        p = STUDY / entry["path"]
        data = p.read_bytes()
        require(len(data) == entry["bytes"], f"Size mismatch: {entry['path']}")
        require(hashlib.sha256(data).hexdigest() == entry["sha256"],
                f"SHA-256 mismatch: {entry['path']}")
    return len(manifest["files"])


def normalized_numeric_strings(raw):
    """Post-hoc diagnostic only: convert canonical nonnegative count strings."""
    obj = copy.deepcopy(e8.parse(raw))
    for h in obj["hypotheses"]:
        for key, value in h["histogram"].items():
            if (isinstance(value, str) and value.isascii() and value.isdigit()
                    and str(int(value)) == value):
                h["histogram"][key] = int(value)
    return json.dumps(obj, ensure_ascii=False)


def replay():
    """Recompute existing reports; throw on mismatch rather than overwriting."""
    verified = verify_archive()
    record7 = read_json(RECORD_007)
    require(record7["experiment"] == "007", "Wrong 007 record")
    rows7 = []
    for row in record7["rounds"]:
        raw = row["response"]["choices"][0]["message"]["content"] or ""
        report = e7.evaluate(raw)
        require(report == row["evaluation"], f"007 mismatch: {row['stage']}")
        rows7.append(dict(stage=row["stage"], score=report["score"],
                          distinct_histograms=report["distinct_valid_count"],
                          distinct_service_profiles=report["distinct_service_profiles"]))
    record8 = read_json(RECORD_008)
    require(record8["experiment"] == "008" and record8["status"] == "complete",
            "Wrong or incomplete 008 record")
    require(record8["datasets"] == e8.datasets(), "008 dataset definitions differ")
    cases = cases_by_id()
    checked = 0
    test_events = []
    for event in record8["events"]:
        if event["kind"] not in ("gepa_evaluation", "test_seed", "test_optimized"):
            continue
        report = e8.score(event["content"], cases[event["case"]])
        require(report == event["evaluation"], f"008 mismatch: {event['kind']} {event['case']}")
        checked += 1
        if event["kind"].startswith("test_"):
            test_events.append(event)
    require(len(test_events) == len(record8["test"]), "008 test count mismatch")
    for event, row in zip(test_events, record8["test"]):
        require(event["case"] == row["case"] and event["kind"] == "test_" + row["arm"]
                and event["evaluation"] == row["evaluation"]
                and event["elapsed"] == row["elapsed"],
                f"008 test summary row mismatch: {row['case']}")
    baseline_scores = []
    for row in record8["baseline"]:
        c = cases[row["case"]]
        report = e8.score(row["output"], c)
        require(report == row["evaluation"], f"008 baseline mismatch: {row['case']}")
        require(e8.score(e8.arithmetic_baseline(c), c) == report,
                f"008 current arithmetic baseline differs: {row['case']}")
        baseline_scores.append(report["score"])
    summary = {}
    for arm in ("seed", "optimized"):
        rows = [r for r in record8["test"] if r["arm"] == arm]
        summary[arm] = dict(
            mean_score=statistics.mean(r["evaluation"]["score"] for r in rows),
            perfect_count=sum(r["evaluation"]["score"] == 1 for r in rows),
            count=len(rows), mean_elapsed=statistics.mean(r["elapsed"] for r in rows))
    summary["arithmetic_baseline"] = dict(mean_score=statistics.mean(baseline_scores))
    summary["delta"] = summary["optimized"]["mean_score"] - summary["seed"]["mean_score"]
    require(summary == record8["summary"], "008 summary mismatch")
    diagnostic = {}
    for arm in ("seed", "optimized"):
        corrected = []
        for e in test_events:
            if e["kind"] != "test_" + arm:
                continue
            raw = e["content"]
            try:
                raw = normalized_numeric_strings(raw)
            except (ValueError, TypeError, KeyError, AttributeError):
                pass
            corrected.append(e8.score(raw, cases[e["case"]])["score"])
        diagnostic[arm] = statistics.mean(corrected)
    return {
        "archive_files_verified": verified,
        "experiment007": rows7,
        "experiment008": {
            "worker_evaluations_verified": checked,
            "baseline_evaluations_verified": len(baseline_scores),
            "strict_summary": summary,
            "post_hoc_numeric_string_diagnostic": diagnostic,
        },
        "note": "Recorded outputs re-scored offline. No inference or GEPA rerun; "
                "post-hoc diagnosis does not replace the strict score.",
    }


def analyze(raw, c):
    """Check each candidate independently; no required count or benchmark score."""
    report = {
        "case": c["id"],
        "observed_capacity": c["capacity"],
        "observed_days": c["days"],
        "observed_rentals": c["observed"],
        "format_ok": False,
        "items": [],
    }
    try:
        hs = e8.parse(raw)["hypotheses"]
        if not isinstance(hs, list) or not hs:
            raise ValueError("hypotheses must be a nonempty list")
    except (ValueError, KeyError, TypeError) as exc:
        report["error"] = str(exc)
        return report
    report["format_ok"] = True
    for i, h in enumerate(hs):
        # Reuse the same numerical check, without the AI benchmark's count
        # and cross-candidate diversity requirements.
        item = e8.score(json.dumps({"hypotheses": [h]}),
                        {**c, "target": 1})["items"][0]
        result = {
            "id": h.get("id", f"H{i+1}") if isinstance(h, dict) else f"H{i+1}",
            "valid": item["valid"],
            "errors": item["errors"],
        }
        for key in ("total_days", "projected_rentals", "mean_demand"):
            if key in item:
                result[key] = item[key]
        if item["valid"]:
            result["mean_served_by_capacity"] = dict(zip(
                range(c["capacity"], c["max_demand"] + 1),
                item["mean_served"]))
        report["items"].append(result)
    report["valid_count"] = sum(item["valid"] for item in report["items"])
    report["count"] = len(hs)
    return report


def demo():
    c = cases_by_id()["T01"]
    report = analyze((HERE / "examples" / "hypotheses.json").read_text(
        encoding="utf-8"), c)
    require(report["format_ok"], "Invalid demo input")
    print("Artificial market T01: observed rentals")
    print(f"Capacity: {c['capacity']}; observed days: {c['days']}")
    print(f"Days per rental count: {c['observed']}")
    print("Hypothesis  mean rentals at 6, 7, 8, 11 bikes")
    for item in report["items"]:
        require(item["valid"], "Demo hypothesis failed")
        values = item["mean_served_by_capacity"]
        print(f"{item['id']:10}  " + "  ".join(f"{values[n]:.3f}" for n in (6, 7, 8, 11)))
    print(f"Valid hypotheses: {report['valid_count']}/{report['count']}")
    print("Compatible hypotheses can imply different benefits from extra bikes.")
    print("These calculations do not establish which hypothesis is true.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="show three compatible demand hypotheses")
    commands.add_parser("replay", help="verify and re-score recorded AI experiments")
    exploration = commands.add_parser("analyze", help="check any number of hypotheses independently")
    exploration.add_argument("--case", default="T01", choices=sorted(cases_by_id()))
    exploration.add_argument("--input", required=True, type=Path)
    score = commands.add_parser("score", help="score a submission against the fixed AI benchmark")
    score.add_argument("--case", default="T01", choices=sorted(cases_by_id()))
    score.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "demo":
        demo()
    elif args.command == "replay":
        print(json.dumps(replay(), ensure_ascii=False, indent=2))
    else:
        c = cases_by_id()[args.case]
        evaluate = analyze if args.command == "analyze" else e8.score
        print(json.dumps(evaluate(args.input.read_text(encoding="utf-8-sig"), c),
                         ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
