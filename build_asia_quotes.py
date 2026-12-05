#!/usr/bin/env python3
"""Build a separate Asia quote-coverage audit for IWMO. Not a complete index replication."""
import csv, json, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
import yfinance as yf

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

def main():
    rows=[]
    for m in UNIVERSE["markets"]:
        for item in m["members"]:
            raw, name = item
            if m["market"] == "China A-shares":
                ticker = raw
            else:
                ticker = raw + m["suffix"]
            rows.append({"name":name, "local_code":raw, "yahoo_ticker":ticker,
                         "market":m["market"], "region":m["region"], "exchange":m["exchange"],
                         "currency":m["currency"], "index_reference":m["index_reference"],
                         "membership_status":"seed_constituent"})
    results=[]
    with ThreadPoolExecutor(max_workers=8) as pool:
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
             "source_note":UNIVERSE["as_of_note"],"source_policy":UNIVERSE["source_policy"],
             "price_source":"Yahoo Finance via yfinance; daily adjusted close; 5-year request",
             "summary":summary,"total_symbols":len(results),
             "developed_asia":[r for r in results if r["region"]=="developed_asia"],
             "emerging_china":[r for r in results if r["region"]=="emerging_china"]}
    (OUT/"asia_quotes.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    fields=["market","region","name","local_code","yahoo_ticker","exchange","currency","index_reference","status","last_close","price_asof","history_sessions","history_start","history_years_approx","return_6m_pct","return_12m_pct","return_3y_pct","error"]
    with (OUT/"asia_quotes.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(results)
    print(json.dumps({"summary":summary,"total":len(results)},ensure_ascii=False))

if __name__=="__main__": main()
