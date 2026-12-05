#!/usr/bin/env python3
"""Historical point-in-time reconstruction of MSCI World Momentum using SWDA proxy holdings."""
import csv, io, json, math, re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import requests
import pandas as pd
import numpy as np
import yfinance as yf
from monitor_holdings import HEADERS, yahoo_ticker

AS_OF = "2026-09-30"
SWDA_PRODUCT_ID = "251882"
IWMO_SNAPSHOT = Path("holdings/snapshots/20260930.json")
CURRENT_PARENT = Path("holdings/parent_universe.json")
OUT_JSON = Path("holdings/historical_model_20260930.json")
OUT_CSV = Path("holdings/historical_model_20260930.csv")
CHUNK_SIZE = 40

def get_historical_swda(as_of):
    url = "https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document"
    params = {"appType":"PRODUCT_PAGE","appSubType":"ISHARES","targetSite":"uk-ishares",
              "locale":"en_GB","portfolioId":SWDA_PRODUCT_ID,"userType":"individual",
              "asOfDate":as_of.replace("-",""),"component":"holdings"}
    r = requests.get(url, params=params, headers=HEADERS, timeout=90)
    r.raise_for_status()
    if "text/csv" not in r.headers.get("content-type","").lower():
        raise RuntimeError("Historical SWDA endpoint did not return CSV: "+r.headers.get("content-type",""))
    raw = r.content.decode("utf-8-sig", errors="replace")
    preview = "\n".join(raw.splitlines()[:3])
    if as_of not in preview:
        raise RuntimeError("SWDA CSV does not confirm requested as-of date: "+preview)
    df = pd.read_csv(io.StringIO(raw), skiprows=2).dropna(how="all")
    rows=[]
    for _,v in df.iterrows():
        ticker=str(v.get("Ticker") or "").strip()
        asset=str(v.get("Asset Class") or "").strip()
        if not ticker or asset.lower()!="equity":
            continue
        try: mv=float(str(v.get("Market Value")).replace(",","").strip())
        except Exception: mv=0.0
        if mv<=0: continue
        rows.append({"ticker":ticker,"name":str(v.get("Name") or "").strip(),
                     "sector":str(v.get("Sector") or "").strip(),"asset_class":asset,
                     "market_value":mv,"location":str(v.get("Location") or "").strip(),
                     "exchange":str(v.get("Exchange") or "").strip(),
                     "market_currency":str(v.get("Market Currency") or "").strip()})
    if len(rows)<800:
        raise RuntimeError(f"Only {len(rows)} SWDA equities returned")
    total=sum(x["market_value"] for x in rows)
    for x in rows:
        x["parent_weight_pct"]=100*x["market_value"]/total
    return rows, r.url, {"as_of_date":as_of,"row_count":len(rows),"market_value_sum":total,
                         "weight_basis":"Market Value normalized across historical SWDA equity rows",
                         "csv_reported_weight_sum":float(pd.to_numeric(df.get("Weight (%)"),errors="coerce").sum())}

def normalized_name(x):
    return re.sub(r"[^A-Z0-9]","",str(x or "").upper())

def yahoo_map():
    current=json.loads(CURRENT_PARENT.read_text(encoding="utf-8"))
    by_ticker={}
    by_name={}
    for x in current.get("holdings",[]):
        if x.get("yahoo_symbol"):
            by_ticker[str(x.get("ticker") or "").upper()]=x["yahoo_symbol"]
            by_name[normalized_name(x.get("name"))]=x["yahoo_symbol"]
    return by_ticker,by_name

def prices_asof(rows, as_of):
    by_ticker,by_name=yahoo_map()
    symbol_rows={}
    unmapped=[]
    for row in rows:
        ticker=str(row["ticker"]).upper()
        sym=by_ticker.get(ticker) or by_name.get(normalized_name(row["name"])) or yahoo_ticker(ticker)
        if not sym:
            unmapped.append(ticker); continue
        row["yahoo_symbol"]=sym
        symbol_rows.setdefault(sym,[]).append(row)
    start=(pd.Timestamp(as_of)-pd.DateOffset(years=4)).date().isoformat()
    end=(pd.Timestamp(as_of)+pd.Timedelta(days=1)).date().isoformat()
    raw={}
    syms=list(symbol_rows)
    for pos in range(0,len(syms),CHUNK_SIZE):
        chunk=syms[pos:pos+CHUNK_SIZE]
        try:
            data=yf.download(chunk,start=start,end=end,interval="1d",auto_adjust=False,
                             group_by="ticker",threads=True,progress=False)
        except Exception as e:
            print("Yahoo batch error",pos,repr(e)); continue
        if data is None or data.empty: continue
        for sym in chunk:
            try:
                if isinstance(data.columns,pd.MultiIndex):
                    if sym in data.columns.get_level_values(0):
                        close=data[sym]["Close"].dropna()
                    elif sym in data.columns.get_level_values(1):
                        close=data.xs(sym,axis=1,level=1)["Close"].dropna()
                    else: continue
                else:
                    close=data["Close"].dropna()
                close.index=pd.to_datetime(close.index).tz_localize(None)
                close=close[close.index<=pd.Timestamp(as_of)]
                if len(close)<274: continue
                p_end,p6,p12=float(close.iloc[-22]),float(close.iloc[-148]),float(close.iloc[-274])
                r6,r12=p_end/p6-1,p_end/p12-1
                vol_close=close.iloc[:-21]  # end the 3y volatility window at T-1 month, like price momentum
                weekly=vol_close.resample("W-FRI").last().dropna().pct_change().dropna()
                if len(weekly)<156: continue
                vol=float(weekly.iloc[-156:].std()*math.sqrt(52))
                if not vol or not np.isfinite(vol): continue
                raw[sym]={"momentum_6m_pct":r6*100,"momentum_12m_pct":r12*100,
                          "volatility_3y_pct":vol*100,"risk_adjusted_6m":r6/vol,
                          "risk_adjusted_12m":r12/vol,"momentum_price_date":str(close.index[-22].date())}
            except Exception:
                continue
        print("Historical Yahoo coverage",as_of,pos+len(chunk),"/",len(syms),"valid",len(raw))
    def zmap(field):
        vals={k:v[field] for k,v in raw.items() if v.get(field) is not None and np.isfinite(v[field])}
        if len(vals)<2: return {}
        arr=np.array(list(vals.values()),dtype=float)
        mu=float(arr.mean());sd=float(arr.std(ddof=0))
        return {k:((v-mu)/sd if sd else 0.0) for k,v in vals.items()}
    z6,z12=zmap("risk_adjusted_6m"),zmap("risk_adjusted_12m")
    combined={}
    for sym in raw:
        if sym in z6 and sym in z12: combined[sym]=.5*z6[sym]+.5*z12[sym]
        elif sym in z6: combined[sym]=z6[sym]
    if combined:
        arr=np.array(list(combined.values()),dtype=float)
        mu=float(arr.mean());sd=float(arr.std(ddof=0))
        for sym,value in combined.items():
            z=(value-mu)/sd if sd else 0.0
            zcap=max(-3.0,min(3.0,z))
            score=1+zcap if zcap>0 else 1/(1-zcap)
            raw[sym].update(momentum_combined_raw=value,momentum_z=z,
                            momentum_z_winsorized=zcap,momentum_score_proxy=score)
    for row in rows:
        row.update(raw.get(row.get("yahoo_symbol"),{}))
    return raw, {"symbols":len(syms),"valid":len(raw),"unmapped":unmapped[:100]}

def main():
    if not IWMO_SNAPSHOT.exists():
        raise FileNotFoundError(IWMO_SNAPSHOT)
    actual=json.loads(IWMO_SNAPSHOT.read_text(encoding="utf-8"))
    actual_eq=[x for x in actual.get("holdings",[]) if str(x.get("Asset Class") or "").lower()=="equity"]
    actual_by_ticker={str(x.get("ticker") or "").upper():x for x in actual_eq}
    rows,source_url,source_meta=get_historical_swda(AS_OF)
    mom,coverage=prices_asof(rows,AS_OF)
    ranked=sorted([x for x in rows if x.get("momentum_combined_raw") is not None],
                  key=lambda x:x["momentum_combined_raw"],reverse=True)
    for i,x in enumerate(ranked,1): x["proxy_rank"]=i
    target=len(actual_eq)
    selected=ranked[:target]
    raw_weights=[max(0,x["parent_weight_pct"])*max(0,x.get("momentum_score_proxy",0)) for x in selected]
    denom=sum(raw_weights)
    model_map={}
    for x,w in zip(selected,raw_weights):
        x["model_weight_pct"]=w/denom*100 if denom else 0
        model_map[x["ticker"].upper()]=x
    for x in rows:
        actual_row=actual_by_ticker.get(x["ticker"].upper())
        x["actual_iwmo_weight_pct"]=float(actual_row.get("weight_pct")) if actual_row else None
        x["in_actual_iwmo"]=actual_row is not None
        x["selected_proxy"]=x in selected
        x.setdefault("model_weight_pct",None)
    matches=[x for x in selected if x["ticker"].upper() in actual_by_ticker]
    actual_top=sorted(actual_eq,key=lambda x:float(x.get("weight_pct") or 0),reverse=True)[:10]
    model_top=sorted(selected,key=lambda x:float(x.get("model_weight_pct") or 0),reverse=True)[:10]
    actual_top_t={str(x.get("ticker") or "").upper() for x in actual_top}
    model_top_t={x["ticker"].upper() for x in model_top}
    paired=[]
    for x in matches:
        a=actual_by_ticker[x["ticker"].upper()]
        paired.append((float(x["model_weight_pct"]),float(a.get("weight_pct") or 0)))
    if len(paired)>=2:
        corr=float(np.corrcoef([x[0] for x in paired],[x[1] for x in paired])[0,1])
        mae=float(np.mean([abs(x[0]-x[1]) for x in paired]))
        rmse=float(np.sqrt(np.mean([(x[0]-x[1])**2 for x in paired])))
    else: corr=mae=rmse=None
    selected_actual_weight=sum(float(actual_by_ticker[x["ticker"].upper()].get("weight_pct") or 0)
                                for x in matches)
    metrics={"as_of_date":AS_OF,"parent_equities":len(rows),"momentum_valid":coverage["valid"],
      "actual_iwmo_equities":len(actual_eq),"target_constituents":target,"selected":len(selected),
      "selected_matches":len(matches),"precision_pct":len(matches)/len(selected)*100 if selected else None,
      "recall_pct":len(matches)/len(actual_eq)*100 if actual_eq else None,
      "actual_weight_captured_pct":selected_actual_weight,
      "weight_correlation_on_matches":corr,"weight_mae_pp":mae,"weight_rmse_pp":rmse,
      "top10_overlap":len(actual_top_t & model_top_t),
      "actual_top10":[{"ticker":x.get("ticker"),"name":x.get("name"),"weight_pct":x.get("weight_pct")} for x in actual_top],
      "model_top10":[{"ticker":x.get("ticker"),"name":x.get("name"),"proxy_rank":x.get("proxy_rank"),
                      "model_weight_pct":x.get("model_weight_pct"),"actual_iwmo_weight_pct":x.get("actual_iwmo_weight_pct")} for x in model_top]}
    output={"generated_at":datetime.now(timezone.utc).isoformat(),"as_of_date":AS_OF,"price_basis":"unadjusted_local_close_auto_adjust_false",
      "source_url":source_url,"source_metadata":source_meta,"price_coverage":coverage,
      "method":"Historical point-in-time proxy: unadjusted local close-price returns (not total return) at 6m/12m excluding latest month; 3y weekly volatility; cross-sectional z-scores across historical SWDA holdings; 50/50 combination; winsorization +/-3; score transform; top N where N is historical IWMO equity count; weight = historical SWDA market-value weight x score.",
      "limitations":["SWDA is an optimized ETF proxy, not the official MSCI World Parent constituents/float-adjusted weights",
       "Historical CSV does not provide ISIN; ticker and normalized-name mapping used for Yahoo symbols and holdings matching",
       "No local currency risk-free rate subtraction",
       "Target constituent count uses historical IWMO equity holdings count as a proxy for MSCI index constituent count",
       "No issuer aggregation, buffer, or 50% partial-turnover adjustment",
       "Historical price series are Yahoo Finance adjusted prices; missing or mis-mapped symbols may bias scores",
       "This is a same-date reconstruction, not an out-of-sample forecast"],
      "metrics":metrics,"holdings":rows}
    OUT_JSON.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf-8")
    fields=list(dict.fromkeys(k for x in rows for k in x))
    with OUT_CSV.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    print("Historical model metrics:",json.dumps(metrics,ensure_ascii=False))
    print("Saved",OUT_JSON,"and",OUT_CSV)

if __name__=="__main__":
    main()
