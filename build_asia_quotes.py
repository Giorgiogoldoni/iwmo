#!/usr/bin/env python3
"""Build a separate Asia quote-coverage audit for IWMO. Not a complete index replication."""
import csv, json, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
import yfinance as yf
import pandas as pd
import requests

ROOT = Path(__file__).parent
UNIVERSE = json.loads((ROOT / "asia_universe.json").read_text(encoding="utf-8"))
OUT = ROOT / "holdings"
OUT.mkdir(exist_ok=True)

def probe(row):
    ticker = row["yahoo_ticker"]
    try:
        hist = yf.Ticker(ticker).history(period="5y", interval="1d", auto_adjust=True, actions=False)
        hist = hist.dropna(subset=["Close"])
        if hist.empty:
            return {**row, "status":"no_history", "history_sessions":0}
        close = float(hist["Close"].iloc[-1])
        asof = hist.index[-1].date().isoformat()
        # MSCI-style momentum window: end one month before the latest close.
        end_idx=len(hist)-22
        end_price=float(hist["Close"].iloc[end_idx]) if end_idx>0 else None
        r6=None; r12=None
        if end_price is not None and end_idx>=126:
            r6=round((end_price/float(hist["Close"].iloc[end_idx-126])-1)*100,2)
        if end_price is not None and end_idx>=252:
            r12=round((end_price/float(hist["Close"].iloc[end_idx-252])-1)*100,2)
        weekly=hist["Close"].iloc[:end_idx+1].resample("W-FRI").last().dropna()
        weekly_returns=weekly.pct_change().dropna().tail(156)
        vol3y=round(float(weekly_returns.std(ddof=1)*(52**0.5)*100),2) if len(weekly_returns)>=130 else None
        ra6=round(r6/vol3y,4) if r6 is not None and vol3y and vol3y>0 else None
        ra12=round(r12/vol3y,4) if r12 is not None and vol3y and vol3y>0 else None
        return {**row, "status":"ok", "last_close":round(close, 6),
                "price_currency":row["currency"], "price_asof":asof,
                "history_sessions":int(len(hist)),
                "history_start":hist.index[0].date().isoformat(),
                "history_years_approx":round(len(hist)/252, 2),
                "return_6m_pct":r6,"return_12m_pct":r12,
                "volatility_3y_weekly_pct":vol3y,
                "risk_adjusted_6m":ra6,"risk_adjusted_12m":ra12,
                "return_3y_pct":round((close/float(hist["Close"].iloc[-757])-1)*100,2) if len(hist)>=757 else None}
    except Exception as exc:
        return {**row, "status":"error", "error":str(exc)[:240], "history_sessions":0}

def add_market_rows(rows, market, region, exchange, currency, suffix, index_reference, members, source, status="index_constituent"):
    seen={r["yahoo_ticker"] for r in rows}
    for item in members:
        code=str(item[0]).strip()
        name=str(item[1]).strip()
        if not code or not name: continue
        ticker=code if code.endswith((".SS",".SZ",".HK",".T",".AX")) else code+suffix
        if ticker in seen: continue
        seen.add(ticker)
        rows.append({"name":name,"local_code":code,"yahoo_ticker":ticker,
                     "market":market,"region":region,"exchange":exchange,"currency":currency,
                     "index_reference":index_reference,"membership_status":status,"membership_source":source})

def load_expanded_universes(rows):
    sources={}
    # Current HSI and CSI 300 constituents from a public monthly-maintained dataset.
    for code,market,region,exchange,currency,suffix,index_ref,url in [
        ("hsi","Hong Kong","developed_asia","Hong Kong Stock Exchange","HKD",".HK","Hang Seng Index",
         "https://yfiua.github.io/index-constituents/constituents-hsi.json"),
        ("csi300","China A-shares","emerging_china","Shanghai / Shenzhen Stock Exchanges","CNY","",
         "CSI 300","https://yfiua.github.io/index-constituents/constituents-csi300.json")]:
        try:
            data=requests.get(url,timeout=30,headers={"User-Agent":"Mozilla/5.0"}); data.raise_for_status()
            items=data.json()
            members=[]
            for x in items:
                symbol=x.get("Symbol") or x.get("symbol") or x.get("Code")
                name=x.get("Name") or x.get("name") or symbol
                if symbol: members.append((symbol,name))
            add_market_rows(rows,market,region,exchange,currency,suffix,index_ref,members,url)
            sources[code]={"status":"ok","count":len(members),"url":url,"classification":"external constituent dataset; not MSCI membership"}
        except Exception as exc:
            sources[code]={"status":"failed","error":str(exc)[:240],"url":url}
    # Nasdaq 100 as a separate US comparison universe (not equivalent to MSCI World).
    url="https://raw.githubusercontent.com/yfiua/index-constituents/main/docs/constituents-nasdaq100.json"
    try:
        data=requests.get(url,timeout=30,headers={"User-Agent":"Mozilla/5.0"}); data.raise_for_status()
        items=data.json()
        members=[(x.get("Symbol"),x.get("Name") or x.get("Symbol")) for x in items if x.get("Symbol")]
        add_market_rows(rows,"Nasdaq 100","us_nasdaq100","NASDAQ","USD","","Nasdaq 100",members,url,"index_constituent_third_party")
        sources["nasdaq100"]={"status":"ok","count":len(members),"url":url,"classification":"third-party current constituent dataset; comparison universe only, not MSCI World membership"}
    except Exception as exc:
        sources["nasdaq100"]={"status":"failed","error":str(exc)[:240],"url":url}
    # TOPIX 500 constituent snapshot sourced from a CSV built from JPX's official Oct-2026 PDF.
    url="https://raw.githubusercontent.com/stock-forecast-lab/Predictions/main/data/universes/JP/topix500_from_20261030.csv"
    try:
        raw=requests.get(url,timeout=30,headers={"User-Agent":"Mozilla/5.0"}); raw.raise_for_status()
        members=[]
        for item in csv.DictReader(raw.text.splitlines()):
            ticker=(item.get("ticker") or "").strip()
            code=(item.get("code") or ticker.replace(".T","")).strip()
            if ticker: members.append((ticker,code or ticker))
        if not members: raise ValueError("TOPIX 500 CSV empty")
        add_market_rows(rows,"Japan","developed_asia","Tokyo Stock Exchange","JPY",".T","TOPIX 500",members,url)
        sources["topix500"]={"status":"ok","count":len(members),"url":url,"source_document_date":"2026-10-07","classification":"third-party CSV transcribed from official JPX TOPIX 500 source PDF; current snapshot"}
    except Exception as exc:
        sources["topix500"]={"status":"failed","error":str(exc)[:240],"url":url}
    # ASX 200 snapshot (198 active constituents, May 2026) from a public screening dataset.
    url="https://raw.githubusercontent.com/siifmelbourne/ASX200_Screener/main/asx200.csv"
    try:
        raw=requests.get(url,timeout=30,headers={"User-Agent":"Mozilla/5.0"}); raw.raise_for_status()
        members=[(line.strip(),line.strip()) for line in raw.text.lstrip("\\ufeff").splitlines()[1:] if line.strip()]
        if not members: raise ValueError("ASX200 CSV empty")
        add_market_rows(rows,"Australia","developed_asia","Australian Securities Exchange","AUD",".AX","S&P/ASX 200 (May 2026 snapshot)",members,url,"constituent_proxy")
        sources["asx200"]={"status":"ok","count":len(members),"url":url,"source_document_date":"2026-05-05","classification":"third-party ASX200 snapshot; not official S&P file, verify current changes"}
    except Exception as exc:
        sources["asx200"]={"status":"failed","error":str(exc)[:240],"url":url}
    return sources

def main():
    rows=[]
    for m in UNIVERSE["markets"]:
        for item in m["members"]:
            raw, name = item
            ticker = raw if m["market"] == "China A-shares" else raw + m["suffix"]
            rows.append({"name":name, "local_code":raw, "yahoo_ticker":ticker,
                         "market":m["market"], "region":m["region"], "exchange":m["exchange"],
                         "currency":m["currency"], "index_reference":m["index_reference"],
                         "membership_status":"seed_constituent","membership_source":"initial seed basket"})
    source_status=load_expanded_universes(rows)
    results=[]
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures=[pool.submit(probe,r) for r in rows]
        for f in as_completed(futures): results.append(f.result())
    results.sort(key=lambda x:(x["region"],x["market"],x["name"]))
    # Cross-check current constituents against the official BlackRock IWMO snapshot.
    # China A-shares are deliberately excluded: they are emerging-market securities,
    # outside the MSCI World developed-market parent universe.
    iwmo_path=OUT/"latest.json"
    iwmo_holdings=[]
    iwmo_snapshot=None
    if iwmo_path.exists():
        try:
            iwmo_payload=json.loads(iwmo_path.read_text(encoding="utf-8"))
            iwmo_snapshot=iwmo_payload.get("downloaded_at")
            iwmo_holdings=[h for h in iwmo_payload.get("holdings",[]) if h.get("Asset Class")=="Equity"]
        except Exception:
            iwmo_holdings=[]
    def clean_name(value):
        import re
        s=re.sub(r"[^A-Z0-9 ]"," ",str(value or "").upper())
        tokens=[t for t in s.split() if t not in {"LTD","LIMITED","INC","CORP","CORPORATION","PLC","CO","COMPANY","GROUP","HOLDINGS"}]
        return " ".join(tokens)
    iwmo_by_ticker={str(h.get("ticker") or h.get("Issuer Ticker") or "").upper():h for h in iwmo_holdings}
    for row in results:
        row["iwmo_match"]="not_checked"
        row["iwmo_weight_pct"]=None
        row["iwmo_match_method"]=None
        row["iwmo_match_name"]=None
        if row["region"]=="emerging_china":
            row["iwmo_match"]="excluded_emerging_market"
            continue
        local=str(row.get("local_code") or "").upper().replace(".T","").replace(".AX","").replace(".HK","")
        hit=None
        method=None
        if row["market"] in {"Nasdaq 100","Japan","Hong Kong"}:
            hit=iwmo_by_ticker.get(local)
            if hit:
                method="exact_ticker"
        if not hit and row["market"]=="Australia":
            target=clean_name(row.get("name"))
            best=(0,None)
            for h in iwmo_holdings:
                score=SequenceMatcher(None,target,clean_name(h.get("name") or h.get("Name"))).ratio()
                if score>best[0]:
                    best=(score,h)
            if best[0]>=0.88:
                hit=best[1]
                method="company_name_similarity"
        if hit:
            row["iwmo_match"]="yes"
            row["iwmo_weight_pct"]=hit.get("weight_pct")
            row["iwmo_match_method"]=method
            row["iwmo_match_name"]=hit.get("name") or hit.get("Name")
        else:
            row["iwmo_match"]="no"
    # Cross-sectional proxy score, calculated separately within each market.
    # This avoids presenting incomplete regional universes as one MSCI World ranking.
    import numpy as np
    for market in sorted({r["market"] for r in results}):
        eligible=[r for r in results if r["market"]==market and r["status"]=="ok" and r.get("risk_adjusted_6m") is not None and r.get("risk_adjusted_12m") is not None]
        if not eligible:
            continue
        a6=np.array([r["risk_adjusted_6m"] for r in eligible],dtype=float)
        a12=np.array([r["risk_adjusted_12m"] for r in eligible],dtype=float)
        z6=(a6-a6.mean())/(a6.std(ddof=0) or 1.0)
        z12=(a12-a12.mean())/(a12.std(ddof=0) or 1.0)
        combined=np.clip((z6+z12)/2,-3,3)
        ranked=sorted(zip(eligible,combined),key=lambda x:x[1],reverse=True)
        for rank,(row,score) in enumerate(ranked,1):
            row["momentum_proxy_z"]=round(float(score),4)
            row["momentum_proxy_rank"]=rank
            row["momentum_proxy_universe_size"]=len(ranked)
    summary={}
    for r in results:
        k=r["market"]; summary.setdefault(k,{"universe":0,"quotes_ok":0,"errors":0,"no_history":0,"history_ge_3y":0})
        summary[k]["universe"]+=1
        summary[k]["quotes_ok"]+=r["status"]=="ok"
        summary[k]["errors"]+=r["status"]=="error"
        summary[k]["no_history"]+=r["status"]=="no_history"
        summary[k]["history_ge_3y"]+=r.get("history_sessions",0)>=757
    payload={"generated_at":datetime.now(timezone.utc).isoformat(),
             "source_note":"Expanded index coverage: TOPIX 500 constituent snapshot (third-party CSV transcribed from JPX source PDF, 2026-10); ASX 200 proxy snapshot (third-party list, 2026-05); Hang Seng Index and CSI 300 from independent constituent dataset; Nasdaq 100 as US comparison universe. These are current or dated index proxies, not historical MSCI World membership.",
             "source_policy":UNIVERSE["source_policy"],"membership_sources":source_status,
             "price_source":"Yahoo Finance via yfinance; daily adjusted close; 5-year request",
             "iwmo_snapshot_at":iwmo_snapshot,"iwmo_source":"BlackRock official IWMO holdings snapshot stored in holdings/latest.json",
             "summary":summary,"total_symbols":len(results),\n             "momentum_proxy_method":"6m and 12m local-currency returns ending T-1 month, divided by 3y weekly volatility; equal-weight z-scores, winsorized at +/-3; ranks are calculated separately within each market and are not official MSCI scores.",
             "us_nasdaq100":[r for r in results if r["region"]=="us_nasdaq100"],
             "developed_asia":[r for r in results if r["region"]=="developed_asia"],
             "emerging_china":[r for r in results if r["region"]=="emerging_china"]}
    (OUT/"asia_quotes.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    fields=["market","region","name","local_code","yahoo_ticker","exchange","currency","index_reference","membership_status","membership_source","iwmo_match","iwmo_weight_pct","iwmo_match_method","iwmo_match_name","momentum_proxy_z","momentum_proxy_rank","momentum_proxy_universe_size","volatility_3y_weekly_pct","risk_adjusted_6m","risk_adjusted_12m","status","last_close","price_asof","history_sessions","history_start","history_years_approx","return_6m_pct","return_12m_pct","return_3y_pct","error"]
    with (OUT/"asia_quotes.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(results)
    print(json.dumps({"summary":summary,"total":len(results),"membership_sources":source_status},ensure_ascii=False))

if __name__ == "__main__":
    main()
