#!/usr/bin/env python3
"""Build a separate Asia quote-coverage audit for IWMO. Not a complete index replication."""
import csv, json, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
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
        return {**row, "status":"ok", "last_close":round(close, 6),
                "price_currency":row["currency"], "price_asof":asof,
                "history_sessions":int(len(hist)),
                "history_start":hist.index[0].date().isoformat(),
                "history_years_approx":round(len(hist)/252, 2),
                "return_6m_pct":round((close/float(hist["Close"].iloc[-127])-1)*100,2) if len(hist)>=127 else None,
                "return_12m_pct":round((close/float(hist["Close"].iloc[-253])-1)*100,2) if len(hist)>=253 else None,
                "return_3y_pct":round((close/float(hist["Close"].iloc[-757])-1)*100,2) if len(hist)>=757 else None}
    except Exception as exc:
        return {**row, "status":"error", "error":str(exc)[:240], "history_sessions":0}

def add_market_rows(rows, market, region, exchange, currency, suffix, index_reference, members, source, status="index_constituent"):
    seen={r["yahoo_ticker"] for r in rows}
    for item in members:
        code=str(item[0]).strip()
        name=str(item[1]).strip()
        if not code or not name: continue
        ticker=code if code.endswith((".SS",".SZ")) else code+suffix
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
    # Nikkei 500 constituents, official Nikkei index component page.
    url="https://indexes.nikkei.co.jp/en/nkave/index/component?idx=nk500av"
    try:
        tables=pd.read_html(requests.get(url,timeout=30,headers={"User-Agent":"Mozilla/5.0"}).text)
        members=[]
        for table in tables:
            cols={str(c).strip().lower():c for c in table.columns}
            code_col=next((v for k,v in cols.items() if "code" in k),None)
            name_col=next((v for k,v in cols.items() if "company" in k or "name" in k),None)
            if code_col is not None and name_col is not None:
                members.extend([(str(a).split(".")[0],str(b)) for a,b in zip(table[code_col],table[name_col]) if pd.notna(a) and pd.notna(b)])
        if not members: raise ValueError("Nikkei 500 table not detected")
        add_market_rows(rows,"Japan","developed_asia","Tokyo Stock Exchange","JPY",".T","Nikkei 500",members,url)
        sources["nikkei500"]={"status":"ok","count":len(members),"url":url,"classification":"official Nikkei 500 constituents"}
    except Exception as exc:
        sources["nikkei500"]={"status":"failed","error":str(exc)[:240],"url":url}
    # ASX 200 list derived from SPDR STW holdings; explicitly marked as a proxy source.
    url="https://stockanalysis.com/list/asx-200-stocks/"
    try:
        tables=pd.read_html(requests.get(url,timeout=30,headers={"User-Agent":"Mozilla/5.0"}).text)
        members=[]
        for table in tables:
            cols={str(c).strip().lower():c for c in table.columns}
            code_col=next((v for k,v in cols.items() if k in ("symbol","ticker")),None)
            name_col=next((v for k,v in cols.items() if "company" in k or "name" in k),None)
            if code_col is not None and name_col is not None:
                members.extend([(str(a).strip(),str(b).strip()) for a,b in zip(table[code_col],table[name_col]) if pd.notna(a) and pd.notna(b)])
        if not members: raise ValueError("ASX 200 table not detected")
        add_market_rows(rows,"Australia","developed_asia","Australian Securities Exchange","AUD",".AX","S&P/ASX 200 (STW holdings proxy)",members,url,"constituent_proxy")
        sources["asx200"]={"status":"ok","count":len(members),"url":url,"classification":"third-party list derived from SPDR STW holdings; not official S&P file"}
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
    summary={}
    for r in results:
        k=r["market"]; summary.setdefault(k,{"universe":0,"quotes_ok":0,"errors":0,"no_history":0,"history_ge_3y":0})
        summary[k]["universe"]+=1
        summary[k]["quotes_ok"]+=r["status"]=="ok"
        summary[k]["errors"]+=r["status"]=="error"
        summary[k]["no_history"]+=r["status"]=="no_history"
        summary[k]["history_ge_3y"]+=r.get("history_sessions",0)>=757
    payload={"generated_at":datetime.now(timezone.utc).isoformat(),
             "source_note":"Expanded index coverage. Nikkei 500 is the official Japan large-cap reference; Australia list is a third-party proxy derived from SPDR STW holdings; HSI and CSI 300 use an independent constituent dataset. These universes are not identical to the MSCI World country universes or MSCI membership.",
             "source_policy":UNIVERSE["source_policy"],"membership_sources":source_status,
             "price_source":"Yahoo Finance via yfinance; daily adjusted close; 5-year request",
             "summary":summary,"total_symbols":len(results),
             "us_nasdaq100":[r for r in results if r["region"]=="us_nasdaq100"],
             "developed_asia":[r for r in results if r["region"]=="developed_asia"],
             "emerging_china":[r for r in results if r["region"]=="emerging_china"]}
    (OUT/"asia_quotes.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    fields=["market","region","name","local_code","yahoo_ticker","exchange","currency","index_reference","membership_status","membership_source","status","last_close","price_asof","history_sessions","history_start","history_years_approx","return_6m_pct","return_12m_pct","return_3y_pct","error"]
    with (OUT/"asia_quotes.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(results)
    print(json.dumps({"summary":summary,"total":len(results),"membership_sources":source_status},ensure_ascii=False))

if __name__ == "__main__":
    main()
