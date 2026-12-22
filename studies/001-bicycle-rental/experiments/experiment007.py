"""Experiment 007: deterministic hypothesis validation and one feedback round.
No dependencies beyond Python 3.9+. LM Studio must already serve the model.
Synthetic development example, not a held-out benchmark or a GEPA run.
"""
import argparse
import json
import urllib.request
from datetime import datetime
from pathlib import Path
from time import perf_counter

OBS = [0, 1, 2, 6, 11, 18, 162]
N = sum(OBS)
CAP = 6
MAX_CAP = 11
PROMPT = """レンタル自転車事業の分析担当者として、限られた自転車で多くの人の利用を実現したい。
場所AとBに合計20台、初期配置はAが14台、Bが6台。観測時間中に返却・補充はない。
Bの200日間の貸出件数別日数は、0件:0日、1件:1日、2件:2日、3件:6日、4件:11日、5件:18日、6件:162日。
この期間のBの初期在庫は毎日6台。今後、再配置によりBの初期在庫を最大11台にできる。
観測実績と完全に一致する、異なる潜在需要の日数別分布を3つ提案してください。
仮説ごとに、需要分布（需要人数をキー、日数を値とする辞書。日数0は省略可）、説明、仮説を区別する観測方法、意思決定への意味を示してください。
日数は非負整数、需要は0以上の整数です。
出力はJSONオブジェクトのみ。コードフェンスや前置きは不要です。
形式: {"hypotheses":[{"id":"H1","histogram":{"0":0},"mechanism":"説明","observation":"観測方法","decision":"意思決定への意味"}]}
histogramの例は形式の説明であり、正解ではありません。
"""

def parse(content):
    s = content.strip()
    if s.startswith("~~~") or s.startswith("```"):
        lines = s.splitlines()
        if len(lines) >= 3 and lines[-1].strip() in ("~~~", "```"):
            s = "\n".join(lines[1:-1])
    return json.loads(s)

def evaluate(content):
    try:
        obj = parse(content)
        hs = obj["hypotheses"]
        if not isinstance(hs, list):
            raise ValueError("hypotheses must be a list")
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        return {"format_ok": False, "score": 0, "errors": [str(exc)], "items": []}
    rows, seen, signatures = [], set(), set()
    for i, h in enumerate(hs):
        row = {"index": i, "valid": False, "distinct": False, "new_service_profile": False, "errors": []}
        try:
            hist = h["histogram"]
            if not isinstance(hist, dict) or not hist:
                raise ValueError("histogram must be a nonempty object")
            pairs = {}
            for k, v in hist.items():
                if not isinstance(k, str) or not k.isascii() or not k.isdigit() or len(k) > 9 or str(int(k)) != k:
                    raise ValueError("demand key must be a canonical nonnegative integer string")
                if type(v) is not int or v < 0:
                    raise ValueError("days must be nonnegative integers")
                if v:
                    pairs[int(k)] = v
            total = sum(pairs.values())
            projected = [0] * (CAP + 1)
            for d, n in pairs.items():
                projected[min(d, CAP)] += n
            row.update(total_days=total, projected_rentals=projected,
                       mean_demand=(sum(d*n for d,n in pairs.items())/total if total else None))
            if total != N:
                row["errors"].append(f"total_days={total}; expected {N}")
            if projected != OBS:
                row["errors"].append(f"projected_rentals={projected}; expected {OBS}")
            if not row["errors"]:
                row["valid"] = True
                sig = tuple(sorted(pairs.items()))
                profile = tuple(sum(min(d,c)*n for d,n in pairs.items()) for c in range(CAP, MAX_CAP+1))
                row["distinct"] = sig not in seen
                row["new_service_profile"] = profile not in signatures
                row["mean_served_by_capacity"] = {str(c): v/N for c,v in zip(range(CAP,MAX_CAP+1),profile)}
                seen.add(sig)
                signatures.add(profile)
                if not row["distinct"]:
                    row["errors"].append("duplicate demand histogram")
                elif not row["new_service_profile"]:
                    row["errors"].append("same expected rental profile at capacities 6 through 11")
            row["text_fields_present"] = all(isinstance(h.get(k), str) and h[k].strip() for k in ("mechanism","observation","decision"))
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            row["errors"].append(str(exc))
        rows.append(row)
    return {"format_ok": len(hs)==3, "hypotheses_count": len(hs),
            "valid_count": sum(r["valid"] for r in rows),
            "distinct_valid_count": len(seen), "distinct_service_profiles": len(signatures),
            "score": min(len(seen),3)/3 if len(hs)==3 else 0,
            "items": rows, "note": "Text claims, real-world plausibility, causal validity and optimal actions are not automatically scored."}

def self_test():
    good = {str(i):n for i,n in enumerate(OBS)}
    bad = dict(good); bad.update({"6":100,"7":50,"8":40,"9":20,"10":3})
    a = {"hypotheses":[{"histogram":good},{"histogram":bad},{"histogram":good}]}
    e = evaluate(json.dumps(a))
    assert e["valid_count"] == 2 and e["distinct_valid_count"] == 1
    assert e["items"][1]["total_days"] == 251
    assert e["items"][1]["projected_rentals"][-1] == 213
    assert abs(e["items"][1]["mean_demand"]-1637/251)<1e-12
    h1=dict(good); h2=dict(good); h3=dict(good)
    h2["6"]=0; h2["7"]=162
    h3["6"]=0; h3["20"]=162
    e=evaluate(json.dumps({"hypotheses":[{"histogram":h} for h in (h1,h2,h3)]}))
    assert e["score"] == 1 and e["distinct_service_profiles"]==3
    assert not evaluate("not json")["format_ok"]
    print("SELF-TEST PASS")

def call(base, model, messages):
    payload={"model":model,"reasoning_effort":"low","temperature":0.3,"messages":messages}
    req=urllib.request.Request(base.rstrip("/")+"/chat/completions", data=json.dumps(payload,ensure_ascii=False).encode("utf-8"), headers={"Content-Type":"application/json"})
    t=perf_counter()
    with urllib.request.urlopen(req,timeout=600) as res:
        response=json.load(res)
    elapsed=perf_counter()-t
    content=response["choices"][0]["message"]["content"] or ""
    return {"request":payload,"response":response,"elapsed_seconds":elapsed,"evaluation":evaluate(content)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-url",default="http://localhost:1234/v1")
    p.add_argument("--model",default="gpt-oss-20b")
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    self_test()
    if a.self_test: return
    output=Path("experiment007_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".json")
    record={"experiment":"007","rounds":[],"note":"Development case, single trial, not a GEPA or held-out benchmark; effort requested but runtime application not verified."}
    messages=[{"role":"user","content":PROMPT}]
    for stage in ("initial","feedback"):
        print("Running",stage,flush=True)
        try:
            r=call(a.base_url,a.model,messages)
        except Exception as exc:
            record["error"]={"stage":stage,"message":str(exc)}
            output.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding="utf-8")
            print("Saved:",output.resolve())
            raise
        r["stage"]=stage
        record["rounds"].append(r)
        output.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding="utf-8")
        e=r["evaluation"]
        print(json.dumps(e,ensure_ascii=False,indent=2))
        if stage=="initial":
            content=r["response"]["choices"][0]["message"]["content"] or ""
            messages=messages+[{"role":"assistant","content":content},{"role":"user","content":"独立したPython評価器からの検証結果です。数値の誤りや重複を修正し、観測と完全一致し、今後の在庫量に応じた貸出見込みが異なる3つの仮説をJSONのみで再提出してください。\n"+json.dumps(e,ensure_ascii=False)}]
    print("Saved:",output.resolve())

if __name__=="__main__":
    main()
