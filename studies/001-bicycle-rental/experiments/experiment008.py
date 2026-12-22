"""Experiment 008: GEPA prompt evolution for censored bike-demand hypotheses.
Python 3.10+; pip install gepa. LM Studio OpenAI-compatible local API.
No API calls or third-party imports in --self-test.
"""
import argparse
import datetime as dt
import importlib.metadata as md
import json
import math
import os
from pathlib import Path
import random
import statistics
import time
import traceback
import urllib.request

SEED = """あなたはレンタル自転車事業の分析担当者です。
観測された貸出件数を説明できる、異なる本当の需要の仮説を考えてください。
観測された事実、仮説、まだ分からないことを区別してください。
各仮説について、説明できる仕組み、確かめるために調べること、経営判断への示唆を示してください。"""

OBJECTIVE = """Improve general-purpose Japanese instructions for generating distinct, mathematically valid latent demand hypotheses from censored rental histograms. Maximize the fixed evaluator score on different markets, not just one histogram. Do not insert case-specific answers. Return revised instructions, not a solution to an example."""
BACKGROUND = """The candidate is only a system prompt for a local gpt-oss-20b worker. A separate, immutable user message supplies the market, number of hypotheses requested and JSON schema. Demand is a nonnegative integer and rentals=min(demand, capacity), with no returns or replenishment. Evaluation checks the exact observed histogram, total days, and distinct expected rental profiles across allowed capacities. Numerical validity is not evidence of causal truth. Text fields are recorded, not scored. Do not alter the case, evaluator, or JSON schema."""

def make_case(name, cap, extra, observed):
    assert len(observed) == cap + 1 and sum(observed) > 0
    # Compositions of the saturated days among cap..max_demand.
    count = math.comb(observed[-1] + extra, extra)
    return dict(id=name, capacity=cap, max_demand=cap+extra,
                observed=observed, days=sum(observed), target=min(3,count))

def datasets():
    # Hand-designed artificial histograms. No real data or hidden true distribution.
    return {
        "train":[
            make_case("T01",6,5,[0,1,2,6,11,18,162]),
            make_case("T02",4,3,[8,12,17,22,41]),
            make_case("T03",9,4,[1,1,3,4,9,15,22,18,17,30]),
        ],
        "validation":[
            make_case("V01",5,4,[2,13,21,32,35,47]),
            make_case("V02",8,3,[0,2,4,7,12,14,19,20,2]),
            make_case("V03",3,2,[8,20,31,41]),
        ],
        "test":[
            make_case("X01",7,6,[0,3,0,9,16,22,25,175]),
            make_case("X02",4,1,[18,27,31,23,1]), # exactly two possibilities
            make_case("X03",6,4,[9,15,23,31,38,4,0]), # exactly one possibility
            make_case("X04",11,3,[0,0,1,1,3,4,8,10,17,20,25,111]),
        ]
    }

def case_prompt(c):
    return f"""ある貸出場所の観測時間開始時の自転車は毎日{c['capacity']}台です。
観測時間中の返却・補充はありません。1人の需要は1件です。
潜在的な需要は0〜{c['max_demand']}件の整数と仮定します。
貸出件数 = min(本当の需要件数, 自転車台数) です。
観測日数: {c['days']}日。
貸出件数別の日数（0件から順番）: {json.dumps(c['observed'])}
この実績を正確に再現する異なる需要分布を{c['target']}個提示してください。
配備台数を増やしたときの貸出件数の期待値が異なる分布を求めます。
JSONオブジェクトのみを返してください。形式は次の通りです。
{{"hypotheses":[{{"id":"H1","histogram":{{"0":0}},"mechanism":"説明","observation":"追加観測","decision":"経営判断への示唆"}}]}}
histogramのキーは需要件数の文字列、値は日数の非負整数。省略したキーの日数は0とみなします。
表示した0件の値は形式例であり、実際の日数は市場データに従ってください。"""

def reject_duplicates(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError(f"duplicate JSON key: {k}")
        d[k]=v
    return d

def parse(raw):
    s=raw.strip()
    if s.startswith("```") and s.endswith("```"):
        lines=s.splitlines()
        if lines[0].strip() in ("```json","```") and lines[-1].strip()=="```":
            s="\n".join(lines[1:-1])
    return json.loads(s,object_pairs_hook=reject_duplicates)

def score(raw,c):
    target=c["target"]; cap=c["capacity"]; upper=c["max_demand"]
    result=dict(score=0.0,format_ok=False,target=target,count=0,
                valid_count=0,distinct_histograms=0,distinct_service_profiles=0,items=[])
    try:
        obj=parse(raw)
        hs=obj["hypotheses"]
        if not isinstance(hs,list): raise ValueError("hypotheses must be a list")
    except (ValueError,KeyError,TypeError) as exc:
        result["error"]=str(exc)
        return result
    result["format_ok"]=True
    result["count"]=len(hs)
    seen=set(); profiles=set()
    for i,h in enumerate(hs):
        item=dict(index=i,valid=False,errors=[])
        result["items"].append(item)
        if not isinstance(h,dict) or not isinstance(h.get("histogram"),dict):
            item["errors"].append("histogram must be an object"); continue
        item["text_fields_present"]=all(isinstance(h.get(k),str) and h[k].strip()
                                       for k in ("mechanism","observation","decision"))
        hist=[0]*(upper+1)
        for k,v in h["histogram"].items():
            if k not in {str(d) for d in range(upper+1)} or type(v) is not int or v<0:
                item["errors"].append(f"invalid histogram entry {k!r}: {v!r}")
            else: hist[int(k)]=v
        if item["errors"]: continue
        projected=[0]*(cap+1)
        for d,n in enumerate(hist): projected[min(d,cap)]+=n
        item.update(total_days=sum(hist),projected_rentals=projected)
        if sum(hist)!=c["days"]: item["errors"].append(f"expected {c['days']} days")
        if projected!=c["observed"]: item["errors"].append(f"expected rentals {c['observed']}")
        if item["errors"]: continue
        item["valid"]=True; result["valid_count"]+=1
        # Exact integer totals avoid floating-point equality artifacts.
        profile=tuple(sum(min(d,b)*n for d,n in enumerate(hist))
                      for b in range(cap,upper+1))
        item.update(distinct_histogram=tuple(hist) not in seen,
                    distinct_service_profile=profile not in profiles,
                    mean_demand=sum(d*n for d,n in enumerate(hist))/c["days"],
                    mean_served=[v/c["days"] for v in profile])
        if tuple(hist) in seen: item["errors"].append("duplicate demand histogram")
        if profile in profiles: item["errors"].append("duplicate service profile")
        seen.add(tuple(hist)); profiles.add(profile)
    result["distinct_histograms"]=len(seen)
    result["distinct_service_profiles"]=len(profiles)
    # Exact requested number required; prevent mass guessing.
    if len(hs)==target: result["score"]=len(profiles)/target
    else: result["error"]=f"expected exactly {target} hypotheses"
    return result

def arithmetic_baseline(c):
    """Construct up to three witnesses. Does not infer the true distribution."""
    cap=c["capacity"]; upper=c["max_demand"]; s=c["observed"][-1]
    h=c["observed"]+[0]*(upper-cap)
    choices=[h[:]]
    if c["target"]>=2:
        a=h[:]; a[cap]-=1; a[cap+1]+=1; choices.append(a)
    if c["target"]>=3:
        a=h[:]
        if upper>=cap+2: a[cap]-=1; a[cap+2]+=1
        else: a[cap]-=2; a[cap+1]+=2
        choices.append(a)
    return json.dumps({"hypotheses":[{"id":f"H{i+1}","histogram":{
        str(d):n for d,n in enumerate(a) if n},
        "mechanism":"数学的に可能な需要分布。原因は未確認。",
        "observation":"貸出できなかった需要を別途観測する。",
        "decision":"事業価値の計算が別途必要。"}
        for i,a in enumerate(choices)]},ensure_ascii=False)

def self_test():
    ds=datasets()
    ids=[c["id"] for cases in ds.values() for c in cases]
    assert len(ids)==len(set(ids))
    for cases in ds.values():
        for c in cases:
            raw=arithmetic_baseline(c)
            assert score(raw,c)["score"]==1.0
    c=ds["train"][0]; obj=parse(arithmetic_baseline(c))
    obj["hypotheses"]=[obj["hypotheses"][0]]*3
    assert score(json.dumps(obj),c)["score"]==1/3
    obj["hypotheses"][0]["histogram"]["6"]=161
    assert score(json.dumps(obj),c)["score"]==0.0
    assert score('{"hypotheses":[]}',c)["score"]==0.0
    assert score('{"hypotheses":[],"hypotheses":[]}',c)["score"]==0.0
    assert score("not JSON",c)["score"]==0.0
    assert ds["test"][1]["target"]==2 and ds["test"][2]["target"]==1
    print("SELF-TEST PASS",flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--budget",type=int,default=32,help="GEPA metric call budget (may finish current iteration)")
    p.add_argument("--repeats",type=int,default=2,help="held-out repeats per prompt")
    p.add_argument("--model",default="gpt-oss-20b")
    p.add_argument("--base-url",default="http://localhost:1234/v1")
    p.add_argument("--effort",choices=["low","medium","high"],default="low")
    p.add_argument("--temperature",type=float,default=0.3)
    args=p.parse_args()
    self_test()
    if args.self_test:return
    if args.budget<12 or args.repeats<1:p.error("budget >=12 and repeats >=1 required")
    from gepa.optimize_anything import optimize_anything
    from gepa.optimize_anything import GEPAConfig,EngineConfig,ReflectionConfig

    stamp=dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out=Path(__file__).resolve().parent/f"experiment008_{stamp}.json"
    ds=datasets()
    data=dict(experiment="008",status="running",settings=vars(args),
              gepa_version=md.version("gepa"),seed_prompt=SEED,
              datasets=ds,events=[],test=[],baseline=[])
    def save():
        tmp=out.with_suffix(".tmp")
        tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
        os.replace(tmp,out)

    def call(messages,kind,max_tokens):
        t=time.perf_counter()
        payload=dict(model=args.model,messages=messages,reasoning_effort=args.effort,
                     temperature=args.temperature,max_tokens=max_tokens,stream=False)
        req=urllib.request.Request(args.base_url.rstrip("/")+"/chat/completions",
                data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type":"application/json","Authorization":"Bearer lm-studio"})
        with urllib.request.urlopen(req,timeout=600) as response:
            r=json.load(response)
        choice=r["choices"][0]; content=choice["message"].get("content") or ""
        event=dict(kind=kind,elapsed=round(time.perf_counter()-t,3),messages=messages,
                   content=content,usage=r.get("usage"),finish_reason=choice.get("finish_reason"))
        data["events"].append(event);save()
        if kind=="reflection" and not content.strip():
            raise RuntimeError("Empty reflection response; inspect saved event.")
        return content,event

    def worker(candidate,c,kind):
        content,event=call([{"role":"system","content":candidate},
                           {"role":"user","content":case_prompt(c)}],kind,4096)
        report=score(content,c)
        event.update(case=c["id"],evaluation=report);save()
        print(f"{kind} {c['id']} score={report['score']:.3f} valid={report['valid_count']}/{c['target']} {event['elapsed']}s",flush=True)
        return content,report,event

    def evaluator(candidate,example):
        raw,report,_=worker(candidate,example,"gepa_evaluation")
        return report["score"],{"market":example,"worker_output":raw,
                                "evaluation":report}

    def reflection_lm(prompt):
        print("GEPA reflection...",flush=True)
        raw,_=call([{"role":"user","content":prompt}],"reflection",6144)
        return raw

    save()
    print(f"Result: {out}\nGEPA version: {data['gepa_version']}",flush=True)
    started=time.perf_counter()
    try:
        data["baseline"]=[dict(case=c["id"],output=arithmetic_baseline(c),
                               evaluation=score(arithmetic_baseline(c),c))
                          for c in ds["test"]]
        save()
        config=GEPAConfig(
            engine=EngineConfig(max_metric_calls=args.budget,parallel=False,
                                seed=42,raise_on_exception=True),
            reflection=ReflectionConfig(reflection_lm=reflection_lm,
                                        reflection_minibatch_size=3))
        result=optimize_anything(seed_candidate=SEED,evaluator=evaluator,
                  dataset=ds["train"],valset=ds["validation"],
                  objective=OBJECTIVE,background=BACKGROUND,config=config)
        best=result.best_candidate
        if not isinstance(best,str) or not best.strip():raise RuntimeError("Expected a nonempty GEPA best prompt")
        data["best_prompt"]=best
        data["gepa_result"]=dict(best_score=getattr(result,"best_score",None),
                                total_evals=getattr(result,"total_evals",
                                                    getattr(result,"total_metric_calls",None)),
                                candidates=getattr(result,"candidates",None),
                                val_aggregate_scores=getattr(result,"val_aggregate_scores",None))
        save()
        print("Held-out paired evaluation (not used by GEPA)",flush=True)
        # Counterbalance order to reduce effects of thermal/load drift.
        rng=random.Random(42)
        tasks=[(rep,c) for rep in range(args.repeats) for c in ds["test"]]
        rng.shuffle(tasks)
        for rep,c in tasks:
            arms=[("seed",SEED),("optimized",best)]
            rng.shuffle(arms)
            for arm,candidate in arms:
                raw,report,event=worker(candidate,c,"test_"+arm)
                data["test"].append(dict(case=c["id"],repeat=rep,arm=arm,
                                          evaluation=report,elapsed=event["elapsed"]))
                save()
        sums={}
        for arm in ("seed","optimized"):
            rows=[x for x in data["test"] if x["arm"]==arm]
            sums[arm]=dict(mean_score=statistics.mean(x["evaluation"]["score"] for x in rows),
                           perfect_count=sum(x["evaluation"]["score"]==1 for x in rows),
                           count=len(rows),mean_elapsed=statistics.mean(x["elapsed"] for x in rows))
        sums["arithmetic_baseline"]=dict(mean_score=statistics.mean(
            x["evaluation"]["score"] for x in data["baseline"]))
        sums["delta"]=sums["optimized"]["mean_score"]-sums["seed"]["mean_score"]
        data["summary"]=sums;data["status"]="complete"
        print(json.dumps(sums,indent=2),flush=True)
    except BaseException as exc:
        data["status"]="interrupted" if isinstance(exc,KeyboardInterrupt) else "error"
        data["error"]=traceback.format_exc()
        raise
    finally:
        data["elapsed_seconds"]=round(time.perf_counter()-started,3)
        save();print(f"Saved: {out}",flush=True)

if __name__=="__main__":main()
