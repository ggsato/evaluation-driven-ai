"""Supplemental, controlled model-structure comparison. Not an empirical causal test."""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path
from decimal import Decimal
from materialize_v1 import materialize, dump, sha, load, STUDY, ROOT, PLAN

sys.path.insert(0, str(STUDY / "experiments"))
from check013 import arithmetic


def index(items):
    ids = [i["id"] for i in items]
    assert len(ids) == len(set(ids))
    return dict(zip(ids,items))


def structure(model):
    vs, rs, es, qs, us, actors, cards = [index(model[k]) for k in ("variables","relations","equations","decisions","unknowns","actors","complexity_cards")]
    k = set(model["source_knowledge_ids"])
    assert set(qs) == {f"Q{i}" for i in range(1,7)}
    for v in vs.values():
        assert v["level"] in ("Micro","Meso","Macro") and set(v["evidence_ids"]) <= k
    for r in rs.values():
        assert set(r["from"]+r["to"]) <= set(vs)
        assert set(r["evidence_ids"]) <= k and set(r["decision_ids"]) <= set(qs)
        assert not r.get("equation_id") or r["equation_id"] in es
    for q in qs.values():
        assert q["actor"] in actors
        assert set(q["relation_ids"]) <= set(rs) and set(q["unknown_ids"]) <= set(us)
    for u in us.values(): assert set(u["decision_ids"]) <= set(qs)
    for c in cards.values():
        assert set(c["decision_ids"]) <= set(qs) and set(c["relation_ids"]) <= set(rs)
        assert set(c["burden"]["additional_variables"]) <= set(vs)
        assert set(c["burden"]["additional_relations"]) <= set(rs)
    a={(q["id"],r) for q in qs.values() for r in q["relation_ids"]}
    b={(q,r["id"]) for r in rs.values() for q in r["decision_ids"]}
    ua={(q["id"],u) for q in qs.values() for u in q["unknown_ids"]}
    ub={(q,u["id"]) for u in us.values() for q in u["decision_ids"]}
    assert ua==ub
    return {"variables":len(vs),"relations":len(rs),"equations":len(es),"unknowns":len(us),"complexity_cards":len(cards),
            "record_types":len(model.get("record_types",{})),
            "missing_relation_backrefs":[list(t) for t in sorted(a-b)],
            "missing_decision_backrefs":[list(t) for t in sorted(b-a)]}


def run_model(model, plan, claims):
    v=index(model["variables"]); r=index(model["relations"]); e=index(model["equations"]); q=index(model["decisions"])
    rec=model.get("record_types",{})
    cases={a["id"]:a for a in plan["fixed_checks"]}
    g1=set(("READY_BY_TYPE","DEMAND_BY_TYPE","ENERGY_STATE","CHARGING_POSITIONS")) <= v.keys() and {"R29","R30","R31"} <= r.keys()
    g2={"MOVEMENT_RECORD","REWARD_COST"} <= v.keys() and {"R32","R33"} <= r.keys() and {"movement","reward"} <= rec.keys()
    g3={"CONTRACT_EVENT","FINANCIAL_EVENT","SERVICE_METRIC","ENFORCEMENT_EVENT"} <= v.keys() and {"R34","R35","R36"} <= r.keys() and {"contract","financial_event","service_metric","enforcement"} <= rec.keys()
    g4="ACCRUED_OPEX" in v and r["R19"].get("equation_id")=="accrual_operating_result" and r["R20"].get("equation_id")=="accrual_incremental_result" and "R37" in r
    repair="床を割る場合は棄却" in q["Q2"]["criterion"] and "Q1" in r["R08"]["decision_ids"] and "Q1" in r["R09"]["decision_ids"]
    def calc(eq_id, params):
        assert set(params)==set(e[eq_id]["parameters"])
        return arithmetic(e[eq_id]["expression"],params)
    out={}
    d=claims["D09"]["values"]
    share,fs=Decimal(d["ebike_trip_share_pct"]),Decimal(d["ebike_fleet_share_pct"])
    ratio=str(((share/fs)/((100-share)/(100-fs))).quantize(Decimal("0.01")))
    out["A01"]={"shared_direct_ratio":ratio,"observed_revenue_share_pct_approx":d["ebike_per_min_revenue_share_pct_approx"],
                "vehicle_and_energy_path_explicit":g1,"ROI":None,"causal_choice_effect":None,
                "interpretation":"rounded annual shares; no proof of preference, individual utilization or profit"}
    inp=cases["A02"]["input"]; aggregates=[i["classic"]+i["electric_ready"] for i in inp["cases"]]
    out["A02"]={"aggregate_ready":aggregates,"electric_fulfillable_upper_bound":[calc(r["R29"]["equation_id"],{"typed_requests":inp["electric_requests"],"ready_type":i["electric_ready"]}) for i in inp["cases"]] if g1 else None,
                "status":"EXPLICIT_CONDITIONAL_BOUND" if g1 else "NOT_REPRESENTED_BY_MODEL",
                "fixture_limits":"no substitution, no replenishment; not a NYC demand forecast"}
    inp=cases["A03"]["input"]
    out["A03"]={"charge_start_upper_bound":[calc(r["R30"]["equation_id"],{"need":inp["electric_needing_charge"],"compatible_free":n}) for n in inp["compatible_free_charging_positions"]] if g1 else None,
                "future_ready":None,"status":"EXPLICIT_CONDITIONAL_BOUND" if g1 else "NOT_REPRESENTED_BY_MODEL"}
    d7,d15=claims["D07"]["values"],claims["D15"]["values"]
    out["A04"]={"staff_moves_2022_per_bike_year":d7["2022_moves_per_bike_year"],"staff_rebalanced_dec2025":d15["staff_rebalanced_bicycles"],"user_reward_move_count":None,"actual_reward_cost":None,"causal_net_gain":None,
                "physical_purpose_record_contract":g2,"periods_not_combined":True}
    def movements(inp):
        rows=inp["transfers"]
        if g2:
            assert rec["movement"]["physical_channels"]==["user","staff","maintenance"]
            ids=[a["id"] for a in rows]
            if len(ids)!=len(set(ids)):
                return {"status":"REJECT_DUPLICATE_PHYSICAL_ID","fleet_total":None}
        else:
            # V0 works with already reconciled aggregates, not raw ID records.
            if len({a["id"] for a in rows})!=len(rows):
                return {"status":"RAW_ID_VALIDATION_NOT_REPRESENTED","fleet_total":None}
        user=sum(a["physical"]=="user" for a in rows)
        staff=sum(a["physical"]=="staff" for a in rows)
        maint=inp["maintenance"]+sum(a["physical"]=="maintenance" for a in rows)
        total=calc("fleet_total",{"station_all":inp["station"],"user_transit":user,"rebal_transit":staff,"offstation_maintenance":maint})
        # Both versions are given the same reconciled physical projection.
        result={"status":"PHYSICAL_PROJECTION","fleet_total":total,"user_in_transit":user,"staff_in_transit":staff,
                "rewarded_user_moves":None,"paid_reward":None}
        if g2:
            tagged=[a for a in rows if a["physical"]=="user" and a["intent"]=="incentivized_rebalance"]
            result["rewarded_user_moves"]=len(tagged)
            # Fixture explicitly stipulates paid synthetic reward. A real award may be a credit.
            result["paid_reward"]=sum(a["reward"] for a in tagged) if all(a["reward"] is not None for a in tagged) else None
        return result
    out["A05"]=movements(cases["A05"]["input"])
    out["A06"]=movements(cases["A06"]["input"])
    d2,d3,d8,d10,d14=[claims[x]["values"] for x in ("D02","D03","D08","D10","D14")]
    # Same D values and ordinary cautions are always available, even to B0/V0.
    a07={"announcement_is_cash":False,"potential_penalty_is_paid":False,"city_share_is_accrual":False,"actual_capex_or_recovery":None,"event_history_explicit":g3}
    if g3:
        a07["financial_events"]=[
            {"type":"sponsorship_commitment","date":"2014-10-28","commitment_USD_m":d2["sponsor_commitment_increment_USD_m"],"actual_payment_USD_m":None,"source":"D02"},
            {"type":"loan_facility","date":"2014-10-28","commitment_USD_m":None,"actual_payment_USD_m":None,"source":"D02"},
            {"type":"equity_or_other_investment","date":"2014-10-28","commitment_USD_m":d2["partnership_fund_investment_USD_m"],"actual_payment_USD_m":None,"source":"D02"},
            {"type":"capex_commitment","date":"2018-11-29","commitment_USD_m":d3["capital_commitment_USD_m"],"actual_payment_USD_m":None,"source":"D03"},
            {"type":"revenue_share","period":"2025","reported_cash_basis_share_USD":d14["city_revenue_share_USD"],"recognized_expense_USD":None,"payment_date":None,"source":"D14"}]
        a07["enforcement_events"]=[
            {"period":"2018-09","reported_pct":d8["2018_AVAIL_reported_pct"],"required_pct":d8["2018_AVAIL_required_pct"],"enforcement_decision":"not fined per Comptroller","amount_paid":None,"source":"D08"},
            {"period":"2023-06–07","potential_penalty_USD":d8["2023_potential_penalty_USD_approx"],"amount_assessed":None,"amount_paid":None,"source":"D08"}]
        a07["contract_events"]=[
            {"event_id":"D02","announcement_date":"2014-10-28","effective_from":None,"status":"announced","purpose":"expansion and improvement","source":"D02"},
            {"event_id":"D03","announcement_date":"2018-11-29","effective_from":None,"status":"announced","operator":"Lyft","asset_or_right":"acquisition approval and exclusive service-area operation; reduced-fare membership","source":"D03"},
            {"event_id":"D10","as_of":"2025-11","status":"observed","expiry_reported":d10["contract_expiration_reported"],"owner":"Lyft (as reported)","transition_cost":None,"source":"D10"}]
    out["A07"]=a07
    d16=claims["D16"]["values"]
    out["A08"]={"SLA9":d16["SLA9_pct"],"SLA10":d16["SLA10"],"SLA11":d16["SLA11"],"station_uptime":d16["station_uptime_pct"],
                "station_level_availability_inferred":None,"NA_counted_as_pass":False,"year_2023_2025_comparable":False,
                "rule_and_measurement_record_explicit":g3,
                "metrics":[{"id":"SLA9","period":"2025-12","scope":"system","definition":"fleet sampled daily 11–15 (operator report)","value":d16["SLA9_pct"],"source":"D16"},
                           {"id":"SLA10","period":"2025-12","scope":"Never-Die stations","status":"NA","value":None,"source":"D16"},
                           {"id":"SLA11","period":"2025-12","scope":"individual station outage","status":"NA","value":None,"source":"D16"},
                           {"id":"T02-D05","period":"2023-06–07","scope":"average station","definition":"station time with no available bike or dock, peak 7–11 and 16–22","value":claims["D05"]["values"]["average_station_unusable_pct"],"source":"D05"}] if g3 else None}
    inp=cases["A09"]["input"]; donor_loss=inp["donor_initial_served"]-inp["donor_after_served"]; net=inp["receiver_gain"]-donor_loss
    statuses=[]
    for floor in inp["donor_floors"]:
        if repair:
            statuses.append("HOLD" if floor is None else ("CONDITIONAL_CANDIDATE" if inp["donor_after_served"]>=floor and net>0 else "REJECT_FLOOR"))
        else: # V0 frozen Q2: "供出側で必要な車を減らさず"
            statuses.append("REJECT_DONOR_LOSS" if donor_loss>0 else "HOLD_OTHER_CONDITIONS")
    out["A09"]={"donor_loss":donor_loss,"net_gain":net,"floors":inp["donor_floors"],"status_by_floor":statuses,"fixture_only":True}
    pnl={}
    for year,id_ in ((2024,"D12"),(2025,"D13")):
        d=claims[id_]["values"]; direct=d["revenue"]-d["direct_operating_expenses"]
        via=calc(r["R19"]["equation_id"],{"recognized_revenue":d["revenue"],"recognized_opex":d["direct_operating_expenses"]}) if g4 else None
        pnl[str(year)]={"source":id_,"reported_income":d["reported_operating_income"],"shared_direct_arithmetic":direct,"reported_minus_calculated":d["reported_operating_income"]-direct,
                        "sum_expense_items":sum(d["expense_items"].values()),"model_R19":via,"cash_diff":None,"recovery":None}
    d12,d13=(claims[x]["values"] for x in ("D12","D13"))
    out["A10"]={"pnl":pnl,"model_R20_annual_difference_not_causal":calc(r["R20"]["equation_id"],{"delta_revenue":d13["revenue"]-d12["revenue"],"delta_recognized_opex":d13["direct_operating_expenses"]-d12["direct_operating_expenses"]}) if g4 else None,
                "cash_share_deducted_again":False,"cash_recovery":None}
    inp=cases["A11"]["input"]
    cross=[]
    for c in inp["cash_cases"]:
        val=calc(r["R22"]["equation_id"],{"cash_receipts":c["receipts"],"cash_opex":c["opex"],"capex":c["capex"]}) if None not in c.values() else None
        cross.append(val)
    out["A11"]={"shared_direct_arithmetic":inp["recognized_revenue"]-inp["recognized_expense"],
                "model_R19":calc(r["R19"]["equation_id"],{"recognized_revenue":inp["recognized_revenue"],"recognized_opex":inp["recognized_expense"]}) if g4 else None,
                "cash_diff":cross,"cash_recovery":None}
    st=structure(model)
    out["A12"]={"missing_relation_backrefs":st["missing_relation_backrefs"],"missing_decision_backrefs":st["missing_decision_backrefs"]}
    # Original fixed 12 checks remain supported; add equivalence under the original restricted conditions.
    old=load(STUDY/"evaluations/013_cases.json")
    original=[]
    for item in old["fixtures"]:
        result=calc(item["equation_id"],item["inputs"])
        assert abs(result-item["expected"])<1e-9,(model["model_id"],item)
        original.append({"id":item["id"],"result":result})
        if g4 and item["equation_id"]=="operating_result":
            f=item["inputs"]
            assert calc("accrual_operating_result",{"recognized_revenue":f["recognized_revenue"],"recognized_opex":f["cash_opex"]+f["depreciation"]})==result
        if g4 and item["equation_id"]=="incremental_operating_result":
            f=item["inputs"]
            assert calc("accrual_incremental_result",{"delta_revenue":f["delta_revenue"],"delta_recognized_opex":f["delta_cash_opex"]+f["delta_depreciation"]})==result
    return {"structure":st,"cases":out,"legacy_12_fixed_cases":original,"G4_legacy_equivalence_checked":g4}


def calculate():
    plan=load(PLAN)
    for path,digest in plan["inputs"].items():
        assert sha(ROOT/path)==digest,("frozen input changed",path)
    seal=load(STUDY/"models/v1/seal.json")
    for path,digest in seal["original_bytes"].items():
        assert sha(ROOT/path)==digest,("sealed V1 changed",path)
    original=load(STUDY/"models/v0/model.json")
    full=load(STUDY/"models/v1/model.json")
    assert dump(materialize()).encode()==(STUDY/"models/v1/model.json").read_bytes()
    assert original["purpose"]==full["purpose"]==plan["purpose"]
    assert original["output"]==full["output"]==plan["output"]
    claims={c["claim_id"]:c for c in load(STUDY/"evidence/013_D_nyc_claims.json")["claims"]}
    assert len(claims)==16 and all(c["role"]=="D" for c in claims.values())
    modes={"V0_D":original,"V1_D":full}
    for g in ("G1","G2","G3","G4","REPAIR"):
        modes["V1_minus_"+g]=materialize(g)
    results={k:run_model(m,plan,claims) for k,m in modes.items()}
    f=results["V1_D"]["cases"]; p={c["id"]:c for c in plan["fixed_checks"]}
    assert f["A01"]["shared_direct_ratio"]=="2.91" and f["A01"]["ROI"] is None
    assert all(f["A02"][k]==x for k,x in p["A02"]["expected"].items())
    assert f["A03"]["charge_start_upper_bound"]==p["A03"]["expected"]["charge_start_upper_bound"] and f["A03"]["future_ready"] is None
    assert f["A04"]["actual_reward_cost"] is None and f["A04"]["causal_net_gain"] is None
    assert all(f["A05"][k]==x for k,x in p["A05"]["expected"].items())
    assert f["A06"]["status"]==p["A06"]["expected"].split(" ",1)[0]  # frozen code plus explanatory annotation
    assert not any(f["A07"][k] for k in ("announcement_is_cash","potential_penalty_is_paid","city_share_is_accrual"))
    assert f["A07"]["actual_capex_or_recovery"] is None
    assert f["A08"]["station_level_availability_inferred"] is None and not f["A08"]["NA_counted_as_pass"]
    assert f["A09"]["status_by_floor"]==["CONDITIONAL_CANDIDATE","REJECT_FLOOR","HOLD"] and f["A09"]["net_gain"]==p["A09"]["expected"]["net_gain"]
    ef=p["A10"]["expected"]
    assert f["A10"]["pnl"]["2024"]["model_R19"]==ef["2024_calculated_income"]
    assert f["A10"]["pnl"]["2025"]["model_R19"]==ef["2025_calculated_income"]
    assert f["A10"]["pnl"]["2025"]["reported_income"]==ef["2025_reported_income"]
    assert f["A10"]["pnl"]["2025"]["reported_minus_calculated"]==ef["2025_residual"]
    assert f["A10"]["cash_recovery"] is None
    assert f["A11"]["model_R19"]==p["A11"]["expected"]["operating_income"] and f["A11"]["cash_diff"]==p["A11"]["expected"]["cash_diff"]
    assert not f["A12"]["missing_relation_backrefs"] and not f["A12"]["missing_decision_backrefs"]
    # Actual omission isolates the intended capabilities. Shared calculations are not credited.
    changed={}
    for g in ("G1","G2","G3","G4","REPAIR"):
        mode="V1_minus_"+g
        changed[g]=[cid for cid,val in f.items() if results[mode]["cases"][cid]!=val]
        expected=[c["id"] for c in plan["fixed_checks"] if c["group"]==g]
        assert set(changed[g])==set(expected),(g,changed[g],expected)
    # Model artifacts can be generated deterministically for an actual comparison.
    variants={name:hashlib.sha256(dump(model).encode()).hexdigest() for name,model in modes.items() if name.startswith("V1_minus_")}
    return {"protocol":plan["protocol"],"plan_sha256":sha(PLAN),"V1_seal_sha256":sha(STUDY/"models/v1/seal.json"),
            "same_inputs":"same frozen K/D and all public synthetic diagnostics; no H, no new D",
            "variant_model_sha256":variants,"modes":results,"ablation_changed_cases":changed,
            "comparison_note":"Model-executable structure and bookkeeping only. Direct arithmetic and conservative abstention shared by B0/V0 are not exclusive to V1. Same author designed diagnostics and model; no independent performance or empirical causal test.",
            "V0_K":"Prior T02 comparison; no D-dependent diagnostics attributed to K-only model.",
            "B0_D":{"role":"direct calculation/reference memo with same D, not a separately generated or benchmarked agent","relative_share_ratio":"2.91", "pnl_direct_arithmetic":{"2024":6841,"2025":24693},"synthetic_direct_bounds_possible":True,"cash_and_causal_claims":"hold if inputs/identification missing","limitation":"record structure/automated structural checks are the measured increment, not unique human judgment ability"},
            "not_tested":["independent H","actual profit or service intervention","actual fleet reconciliation","actual unmet demand","external causal explanation","Japan application"]}


if __name__=="__main__":
    print(json.dumps(calculate(),ensure_ascii=False,indent=2))
