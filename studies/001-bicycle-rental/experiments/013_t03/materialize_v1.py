"""Build V1 and actual structural ablations from immutable V0 + revision_delta."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path

STUDY = Path(__file__).resolve().parents[2]
ROOT = STUDY.parents[1]
BASE = STUDY / "models/v0/model.json"
DELTA = STUDY / "models/v1/revision_delta.json"
PLAN = STUDY / "experiments/013_t03/revision_plan.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def materialize(omit=None):
    model = copy.deepcopy(load(BASE))
    delta = load(DELTA)
    assert sha(BASE) == delta["base_model_sha256"]
    assert sha(PLAN) == delta["fixed_plan_sha256"]
    order = delta["group_order"]
    if omit is not None and omit not in order:
        raise ValueError("unknown module: " + omit)
    model["model_id"] = "V1" if omit is None else "V1-minus-" + omit
    model["scope"]["subject"] = "Citi Bikeの2013〜2025年D照合を受け、構造・採否境界の修正を比較する。将来の地方都市比較とH実証は未実施。"
    model["scope"]["evidence_boundary"] = "既知Kと固定D（8資料16主張）を使用。観測事実、報告値、計画、推定と仮説を分ける。Hは取得しない。"
    model["scope"]["comparison"] = "同じK/Dと公開の人工診断をV0、V1および各要素除去版に提示。B0も同じ証拠から合理的な判断を行える。因果・実施効果は未評価。"
    # Explicit model-level record definitions are added only by active modules.
    model["record_types"] = {}
    active = [g for g in order if g != omit]
    model["revision"] = {"base_model_id":"V0","base_model_sha256":sha(BASE),"delta_sha256":sha(DELTA),
                         "fixed_plan_sha256":sha(PLAN),"active_groups":active,"omitted_group":omit,
                         "evidence_role":"K+D; H not read","independent_causal_validation":False}
    model["source_knowledge_ids"] = list(dict.fromkeys(model["source_knowledge_ids"] + [c["claim_id"] for c in load(STUDY / "evidence/013_D_nyc_claims.json")["claims"]]))
    for name in active:
        group = delta["groups"][name]
        for field, target in [("variables","variables"),("relations","relations"),("equations","equations"),("unknowns","unknowns"),("cards","complexity_cards")]:
            model[target].extend(copy.deepcopy(group[field]))
        for k,v in group["record_types"].items():
            assert k not in model["record_types"]
            model["record_types"][k] = copy.deepcopy(v)
        for u in group["updates"]:
            collection = u["collection"]
            target = model[collection] if u["id"] is None else next(i for i in model[collection] if i["id"]==u["id"])
            f, val, op = u["field"], copy.deepcopy(u["value"]), u["op"]
            if op in ("set","replace_prefix_v0"):
                target[f] = val
            elif op == "append_text":
                target[f] += val
            elif op == "append_list":
                target[f] += val
            else:
                raise ValueError(op)
        # Only newly added edges are made reciprocal here. Existing defects are
        # isolated by REPAIR, not silently corrected in other ablations.
        qs = {q["id"]:q for q in model["decisions"]}
        for r in group["relations"]:
            for q in r["decision_ids"]:
                if r["id"] not in qs[q]["relation_ids"]:
                    qs[q]["relation_ids"].append(r["id"])
        for u in group["unknowns"]:
            for q in u["decision_ids"]:
                if u["id"] not in qs[q]["unknown_ids"]:
                    qs[q]["unknown_ids"].append(u["id"])
    return model


def dump(model):
    return json.dumps(model,ensure_ascii=False,indent=2)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--omit",choices=load(DELTA)["group_order"])
    args = parser.parse_args()
    print(dump(materialize(args.omit)),end="")
