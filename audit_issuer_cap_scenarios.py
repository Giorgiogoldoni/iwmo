#!/usr/bin/env python3
"""Compare issuer-weight cap scenarios for the September and November IWMO reviews."""
import json,re,math
from pathlib import Path
from statistics import mean,pstdev

ROOT=Path("holdings")
CASES=[
 {"tag":"2026-09-30","review":ROOT/"review_sep2026.json","actual":ROOT/"snapshots"/"20260930.json","previous":ROOT/"snapshots"/"20260630.json"},
 {"tag":"2026-11-30","review":ROOT/"review_nov2026.json","actual":ROOT/"snapshots"/"20261130.json","previous":ROOT/"snapshots"/"20260930.json"},
]

def normalized_name(value):
    return re.sub(r"[^A-Z0-9]","",str(value or "").upper())

def security_key(row):
    isin=str(row.get("isin") or row.get("ISIN") or "").strip().upper()
    if isin:return "ISIN:"+isin
    ticker=normalized_name(row.get("ticker") or row.get("Issuer Ticker"))
    exchange=normalized_name(row.get("exchange") or row.get("Exchange"))
    name=normalized_name(row.get("name") or row.get("Name"))
    if ticker and exchange:return "TICKEREX:"+ticker+"|"+exchange
    if ticker and name:return "TICKERNAME:"+ticker+"|"+name
    if ticker:return "TICKER:"+ticker
    return "NAME:"+name

def issuer_key(item):
    name=str(item.get("name") or item.get("Name") or item.get("ticker") or "").upper()
    name=re.sub(r"\bCLASS\s+[A-Z0-9]+\b"," ",name)
    name=re.sub(r"\bSERIES\s+[A-Z0-9]+\b"," ",name)
    name=re.sub(r"\b(ORDINARY SHARES|ORDINARY|SPONSORED ADR|ADR|ADS)\b"," ",name)
    return re.sub(r"\s+"," ",re.sub(r"[^A-Z0-9]+"," ",name)).strip()

def apply_issuer_cap(items,weights,cap=5.0):
    groups={}
    for i,item in enumerate(items):
        groups.setdefault(issuer_key(item),[]).append(i)
    totals={k:sum(weights[i] for i in ids) for k,ids in groups.items()}
    allocated,active,remaining={},set(totals),100.0
    while active:
        denom=sum(totals[k] for k in active)
        if denom<=0:break
        scale=remaining/denom
        over=[k for k in active if totals[k]*scale>cap+1e-10]
        if not over:
            for k in active:allocated[k]=totals[k]*scale
            break
        for k in over:
            allocated[k]=cap
            remaining-=cap
            active.remove(k)
    out=[0.0]*len(items)
    for k,ids in groups.items():
        total=totals[k]
        for i in ids:out[i]=allocated.get(k,0.0)*weights[i]/total if total else 0.0
    return out

def metrics(selected,weights,actual_count,actual_top):
    matched=[(x,w) for x,w in zip(selected,weights) if x.get("actual_iwmo_weight_pct") is not None]
    xs=[float(w) for _,w in matched]
    ys=[float(x["actual_iwmo_weight_pct"]) for x,_ in matched]
    if len(xs)>1:
        mx,my=mean(xs),mean(ys)
        cov=mean([(x-mx)*(y-my) for x,y in zip(xs,ys)])
        sx=math.sqrt(mean([(x-mx)**2 for x in xs]))
        sy=math.sqrt(mean([(y-my)**2 for y in ys]))
        corr=cov/(sx*sy) if sx and sy else None
        mae=mean([abs(x-y) for x,y in zip(xs,ys)])
        rmse=math.sqrt(mean([(x-y)**2 for x,y in zip(xs,ys)]))
    else:corr=mae=rmse=None
    model_top=[x.get("security_id") for x,_ in sorted(zip(selected,weights),key=lambda p:p[1],reverse=True)[:10]]
    return {
      "selected_count":len(selected),"matched_count":len(matched),
      "precision_pct":len(matched)/len(selected)*100 if selected else None,
      "recall_pct":len(matched)/actual_count*100 if actual_count else None,
      "actual_weight_captured_pct":sum(ys),
      "weight_correlation_on_matches":corr,"weight_mae_pp":mae,"weight_rmse_pp":rmse,
      "top10_overlap":len(set(model_top)&set(actual_top))
    }

def run_case(case):
    review=json.loads(case["review"].read_text(encoding="utf-8"))
    actual=json.loads(case["actual"].read_text(encoding="utf-8"))
    previous=json.loads(case["previous"].read_text(encoding="utf-8"))
    selected=[x for x in review["holdings"] if x.get("selected_buffer")]
    if len(selected)!=review["metrics"]["rank_buffer_plus_partial_turnover_50"]["selected_count"]:
        raise RuntimeError(f"{case['tag']}: selected rows do not match model metrics")
    prev_equities=[x for x in previous.get("holdings",[]) if str(x.get("Asset Class") or "").lower()=="equity"]
    current=json.loads((ROOT/"parent_universe.json").read_text(encoding="utf-8"))
    isin_by_tn={}
    for x in current.get("holdings",[]):
        if x.get("isin"):
            isin_by_tn[normalized_name(x.get("ticker"))+"|"+normalized_name(x.get("name"))]=str(x.get("isin")).strip().upper()
    for x in prev_equities:
        if not x.get("isin"):
            x["isin"]=isin_by_tn.get(normalized_name(x.get("ticker"))+"|"+normalized_name(x.get("name")),"")
    prev_by_id={}
    for x in prev_equities:prev_by_id[security_key(x)]=x
    previous_total=sum(float(x.get("weight_pct") or 0) for x in prev_by_id.values())
    raw=[max(0.0,float(x.get("parent_weight_pct") or 0))*max(0.0,float(x.get("momentum_score_proxy") or 0)) for x in selected]
    denom=sum(raw)
    if denom<=0:raise RuntimeError(f"{case['tag']}: no positive pro-forma weight")
    pro=[x/denom*100 for x in raw]
    pro_cap=apply_issuer_cap(selected,pro,5.0)
    def partial(pro_weights):
        values=[]
        for item,pro_weight in zip(selected,pro_weights):
            old=(float(item.get("previous_iwmo_weight_pct") or 0)/previous_total*100
                 if item.get("in_previous_iwmo") and previous_total else 0.0)
            values.append(old+(pro_weight-old)*0.5)
        total=sum(values)
        return [x/total*100 for x in values] if total else values
    no_cap=partial(pro)
    cap_pre=partial(pro_cap)
    cap_5=apply_issuer_cap(selected,cap_pre,5.0)
    stored=[float(x.get("buffer_partial50_weight_pct") or 0) for x in selected]
    max_diff=max((abs(a-b) for a,b in zip(stored,cap_5)),default=0.0)
    # Map actual snapshot securities to the security IDs used by the historical Parent rows.
    ticker_exchange_to_id={}
    for x in review["holdings"]:
        ticker=normalized_name(x.get("ticker"))
        exchange=normalized_name(x.get("exchange"))
        if ticker and exchange:ticker_exchange_to_id[ticker+"|"+exchange]=x.get("security_id")
    actual_equities=[x for x in actual.get("holdings",[]) if str(x.get("Asset Class") or "").lower()=="equity"]
    actual_top=[]
    for x in sorted(actual_equities,key=lambda y:float(y.get("weight_pct") or 0),reverse=True)[:10]:
        key=security_key(x)
        if key.startswith("ISIN:"):
            actual_top.append(key)
        else:
            actual_top.append(ticker_exchange_to_id.get(normalized_name(x.get("ticker"))+"|"+normalized_name(x.get("Exchange"))))
    actual_top=[x for x in actual_top if x]
    actual_count=int(review["metrics"]["actual_iwmo_equities"])
    return {
      "as_of_date":case["tag"],"target_constituents":review["metrics"]["target_constituents"],
      "issuer_cap_pct":5.0,"previous_equity_weight_total_pct":previous_total,"previous_isin_mapped_count":sum(1 for x in prev_equities if x.get("isin")),
      "stored_cap_vs_recalculated_max_abs_diff_pp":max_diff,
      "no_cap":metrics(selected,no_cap,actual_count,actual_top),
      "cap_5pct":metrics(selected,cap_5,actual_count,actual_top)
    }

results=[run_case(case) for case in CASES]
out={"generated_at":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
     "purpose":"Sensitivity test: no issuer cap versus 5% issuer cap, holding selection, buffer and 50% partial turnover constant",
     "cases":results}
(ROOT/"issuer_cap_scenario_audit.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(out,ensure_ascii=False))
