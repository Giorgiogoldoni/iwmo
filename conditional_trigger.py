#!/usr/bin/env python3
"""Proxy test for MSCI Momentum conditional rebalancing trigger using URTH (MSCI World ETF)."""
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import yfinance as yf

OUT=Path("holdings/conditional_rebalance_2026.json")
START="2012-01-01"
END="2026-12-01"
def main():
    data=yf.download("URTH",start=START,end=END,interval="1d",auto_adjust=False,
                     progress=False,threads=False)
    if data is None or data.empty:
        raise RuntimeError("No URTH daily price data")
    close=data["Close"].dropna()
    if isinstance(close,pd.DataFrame): close=close.iloc[:,0]
    close.index=pd.to_datetime(close.index).tz_localize(None)
    returns=close.pct_change().dropna()
    vol={}
    month_ends=close.resample("ME").last().dropna().index
    for m in month_ends:
        start=m-pd.DateOffset(months=3)
        w=returns[(returns.index>start)&(returns.index<=m)]
        if len(w)>=45:
            vol[m]=float(w.std()*np.sqrt(250))
    deltas={}
    months=sorted(vol)
    for i in range(1,len(months)):
        prev,cur=months[i-1],months[i]
        if vol[prev]>0:
            deltas[cur]=vol[cur]/vol[prev]-1
    if not deltas:
        raise RuntimeError("Not enough monthly volatility history")
    threshold=float(np.percentile(list(deltas.values()),95))
    def month_end(iso):
        target=pd.Timestamp(iso)
        return next((m for m in vol if m.year==target.year and m.month==target.month),None)
    sep=month_end("2026-09-30")
    octo=month_end("2026-10-31")
    feb=month_end("2026-02-28")
    mar=month_end("2026-03-31")
    if not all([sep,octo,feb,mar]):
        raise RuntimeError("Required month-end volatility observations missing")
    nov_delta=vol[octo]/vol[sep]-1
    apr_delta=vol[mar]/vol[feb]-1
    result={"generated_at":datetime.now(timezone.utc).isoformat(),
      "reference_proxy":"URTH (iShares MSCI World ETF), unadjusted Close",
      "history_start":str(close.index.min().date()),"history_end":str(close.index.max().date()),
      "volatility_definition":"annualized standard deviation of daily local price returns over trailing 3 months, sqrt(250)",
      "threshold_percentile":95,"threshold_monthly_change_pct":threshold*100,
      "november_2026":{"v_previous_month_end":vol[sep],"v_current_month_end":vol[octo],
        "monthly_change_pct":nov_delta*100,"trigger_proxy":bool(nov_delta>threshold)},
      "april_2026_known_event_check":{"v_previous_month_end":vol[feb],"v_current_month_end":vol[mar],
        "monthly_change_pct":apr_delta*100,"trigger_proxy":bool(apr_delta>threshold),
        "official_ad_hoc_announcement_exists":True},
      "monthly_changes_count":len(deltas),
      "limitations":["URTH is an ETF proxy, not the official MSCI World index series",
        "URTH history begins in 2012, shorter than MSCI World index history",
        "The official trigger is calculated from MSCI World Index returns; this proxy is a diagnostic only"]}
    OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    main()
