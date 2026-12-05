#!/usr/bin/env python3
"""Inspect archived IWMO holdings workbook and identify genuine point-in-time snapshots."""
import json,re
from pathlib import Path
from datetime import datetime
import pandas as pd
src=Path("holdings/IWMO_holdings_history.xlsx")
out=Path("holdings/iwmo_history_workbook_audit.json")
book=pd.ExcelFile(src)
report={"source":str(src),"generated_at":datetime.utcnow().isoformat()+"Z","sheets":[]}
for sheet in book.sheet_names:
    df=pd.read_excel(src,sheet_name=sheet,header=None)
    info={"sheet":sheet,"rows":int(df.shape[0]),"columns":int(df.shape[1]),
          "preview":df.head(5).where(pd.notna(df),None).values.tolist()}
    if sheet=="Daily raw history" and not df.empty:
        df.columns=[str(x) for x in df.iloc[0].tolist()]
        df=df.iloc[1:].copy()
        def asof(url):
            m=re.search(r"asOfDate=(\\d{8})",str(url))
            return m.group(1) if m else None
        df["source_asof"]=df["source_url"].map(asof)
        df["date"]=df["date"].astype(str)
        grouped=df.groupby(["source_status","source_asof","date"],dropna=False).agg(
            rows=("ticker","count"),unique_tickers=("ticker","nunique"),weight_sum=("weight_pct","sum")).reset_index()
        info["snapshot_groups"]=grouped.to_dict(orient="records")
        info["source_status_counts"]=df["source_status"].value_counts(dropna=False).to_dict()
        info["source_asof_dates"]=sorted([str(x) for x in df["source_asof"].dropna().unique()])
        info["capture_dates"]=sorted([str(x) for x in df["date"].dropna().unique()])
        top=[]
        for (status,asof_date,date_value),g in df.groupby(["source_status","source_asof","date"],dropna=False):
            top.append({"source_status":status,"source_asof":asof_date,"capture_date":date_value,
                        "top10":g.sort_values("weight_pct",ascending=False)[["ticker","name","weight_pct"]].head(10).to_dict(orient="records")})
        info["top10_by_snapshot"]=top
    if sheet=="Weight history" and not df.empty:
        info["date_columns"]=[str(x) for x in df.iloc[0].tolist()[3:]]
    report["sheets"].append(info)
out.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
summary=[]
for s in report["sheets"]:
    if s["sheet"]=="Daily raw history":
        summary=[{"source_status":x["source_status"],"source_asof":x["source_asof"],"capture_date":x["date"],"rows":x["rows"],"unique_tickers":x["unique_tickers"],"weight_sum":x["weight_sum"]} for x in s.get("snapshot_groups",[])]
print(json.dumps({"daily_raw_groups":summary,"weight_history_dates":next((s.get("date_columns") for s in report["sheets"] if s["sheet"]=="Weight history"),[])},ensure_ascii=False))
