"""Supplemental D-only evidence-ledger and numerical checks; no empirical scoring."""
import hashlib
import json
from pathlib import Path
from decimal import Decimal

STUDY = Path(__file__).resolve().parents[1]
ROOT = STUDY.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def calculate():
    plan_path = STUDY / "evidence/013_evidence_plan.json"
    plan = load(plan_path)
    ledger = load(STUDY / "evidence/013_D_nyc_claims.json")
    model = load(STUDY / "models/v0/model.json")
    assert sha(plan_path) == ledger["plan_sha256"]
    assert sha(STUDY / "experiments/013/freeze.json") == plan["immutable_baseline"]["fixed_inputs_sha256"]
    for name, expected in plan["immutable_baseline"]["model_hashes"].items():
        assert sha(ROOT / name) == expected
    refs = {r["id"] for r in model["relations"]}
    questions = {q["id"] for q in model["decisions"]}
    sources = {x["source_id"]: x for x in ledger["sources"]}
    claims = {x["claim_id"]: x for x in ledger["claims"]}
    assert len(sources) == ledger["source_count"] == len(ledger["sources"]) <= plan["constraints"]["D_max_sources"]
    assert len(claims) == ledger["claim_count"] == len(ledger["claims"]) <= plan["constraints"]["D_max_claims"]
    assert {x["source_id"] for x in claims.values()} == set(sources)
    for c in claims.values():
        s = sources[c["source_id"]]
        assert c["role"] == s["role"] == "D"
        assert c["URL"] == s["URL"] and c["source_family"] == s["source_family"]
        assert c["locator"] and c["period"] and c["definition"] and c["limitations"]
        assert set(c["relations"]) <= refs and set(c["decision_ids"]) <= questions
    assert set.union(*(set(c["decision_ids"]) for c in claims.values())) == questions
    result = {
        "role": "supplemental documentary arithmetic, not original 013-P1 synthetic score or independent H",
        "plan_sha256": sha(plan_path), "ledger_sha256": sha(STUDY / "evidence/013_D_nyc_claims.json"),
        "model_hashes_unchanged": True,
        "ledger_reference_and_budget_checks": "PASS",
        "source_count": len(sources), "claim_count": len(claims),
        "finance_unit": "USD thousands; operator market including Jersey City/Hoboken, annual accrual; not cash",
        "finance": {},
    }
    rows = {}
    for year, id_ in ((2024, "D12"), (2025, "D13")):
        v = claims[id_]["values"]
        rev = v["revenue"]
        exp = v["direct_operating_expenses"]
        op = v["reported_operating_income"]
        rows[year] = {"revenue": rev, "expense": exp, "reported_operating_income": op,
                      "calculated_operating_income": rev - exp, "reported_minus_calculated": op - (rev-exp),
                      "margin_pct_reported": str((Decimal(op)*100/Decimal(rev)).quantize(Decimal("0.01"))),
                      "expense_items_sum": sum(v["expense_items"].values()),
                      "expense_excluding_depreciation_NOT_cash": exp-v["expense_items"]["depreciation"]}
        assert v["ridership_revenue"] + v["sponsorship_revenue"] == rev
        assert rows[year]["expense_items_sum"] == exp
    result["finance"] = rows
    result["finance_change_2025_minus_2024"] = {k: rows[2025][k]-rows[2024][k] for k in ("revenue","expense","reported_operating_income","calculated_operating_income")}
    result["finance_income_residual_note"] = "2025 reported income differs by -1 thousand USD from arithmetic on displayed totals; possible rounding; cause not established. No imputing cash opex."
    v = claims["D15"]["values"]
    computed = Decimal(v["trips_month"]) / Decimal(v["days"]) / Decimal(v["average_bike_fleet"])
    result["operator_monthly_diagnostic"] = {"reported_rides_per_bike_day": v["reported_trips_per_bike_day"], "simple_ratio": str(computed.quantize(Decimal("0.0001"))), "status": "UNRECONCILED_DEFINITION; not a confirmed reporting error"}
    v = claims["D09"]["values"]
    # An approximate relative utilization per unit of reported fleet share, not causal effect.
    e, f = Decimal(v["ebike_trip_share_pct"]), Decimal(v["ebike_fleet_share_pct"])
    result["ebike_relative_ride_share_per_fleet_share"] = str(((e/f)/((100-e)/(100-f))).quantize(Decimal("0.01")))
    result["ebike_ratio_limitation"] = "Approximate ratio from rounded annual shares; assumes comparable fleet exposure, not individual preference or profitability."
    result["not_tested"] = ["raw station-level conservation", "actual cash and investment recovery", "unmet demand", "causal intervention effect", "independent H", "V1 and ablation"]
    return result


if __name__ == "__main__":
    print(json.dumps(calculate(), ensure_ascii=False, indent=2))
