#!/usr/bin/env python3
"""Retrieve point-in-time IWMO and SWDA BlackRock snapshots if the historical API serves them."""
import csv,io,json
from pathlib import Path
from datetime import datetime,timezone
import requests,pandas as pd
from monitor_holdings import HEADERS
OUT=Path("holdings"); (OUT/"snapshots").mkdir(parents=True,exist_ok=True); (OUT/"parent_snapshots").mkdir(parents=True,exist_ok=True); (OUT/"raw_csv").mkdir(parents=True,exist_ok=True)
def mv_num(x):
 try:return float(str(x.get("Market Value") or "").replace(",","").strip())
 except:return 0.0
def id_maps():
 maps={}
 for path in [OUT/"snapshots"/"20260930.json",OUT/"latest.json",OUT/"parent_universe.json"]:
  if not path.exists():continue
  try:doc=json.loads(path.read_text(encoding="utf-8"))
  except:continue
  for x in doc.get("holdings",[]):
   t=str(x.get("ticker") or x.get("Ticker") or x.get("Issuer Ticker") or "").strip().upper()
   n=str(x.get("name") or x.get("Name") or "").strip().upper()
   isin=str(x.get("isin") or x.get("ISIN") or "").strip().upper()
   if isin:
    if t:maps["T:"+t]=isin
    if n:maps["N:"+n]=isin
 return maps
ISIN_MAP=id_maps()
ASOF="20260331"
ASOF_DISPLAY="2026-03-31"
BASE="https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document"
def fetch(pid,label):
 params={"appType":"PRODUCT_PAGE","appSubType":"ISHARES","targetSite":"uk-ishares","locale":"en_GB","portfolioId":pid,"userType":"individual","asOfDate":ASOF,"component":"holdings"}
 r=requests.get(BASE,params=params,headers=HEADERS,timeout=90);r.raise_for_status()
 ct=r.headers.get("content-type","").lower()
 if "text/csv" not in ct: raise RuntimeError(f"{label}: expected CSV, got {ct}; body={r.text[:300]}")
 raw=r.content.decode("utf-8-sig",errors="replace")
 preview="\n".join(raw.splitlines()[:3])
 if ASOF_DISPLAY not in preview: raise RuntimeError(f"{label}: API did not confirm {ASOF_DISPLAY}: {preview}")
 df=pd.read_csv(io.StringIO(raw),skiprows=2).dropna(how="all")
 rows=[]
 for _,v in df.iterrows():
  ticker=str(v.get("Ticker") or "").strip()
  asset=str(v.get("Asset Class") or "").strip()
  if not ticker: continue
  try: weight=float(str(v.get("Weight (%)")).replace(",","").strip())
  except: weight=None
  row={"ticker":ticker,"name":str(v.get("Name") or "").strip(),"isin":str(v.get("ISIN") or "").strip().upper(),
       "Sector":str(v.get("Sector") or "").strip(),"Asset Class":asset,"Market Value":str(v.get("Market Value") or ""),
       "weight_pct":weight,"Nominal":str(v.get("Quantity") or v.get("Nominal") or ""),
       "Market Currency":str(v.get("Market Currency") or ""),"Exchange":str(v.get("Exchange") or "")}
  rows.append(row)
 if len(rows)<100: raise RuntimeError(f"{label}: only {len(rows)} rows parsed")
 return raw,rows,r.url,{"label":label,"portfolio_id":pid,"as_of_date":"2026-03-31","rows":len(rows),
                        "equity_rows":sum(1 for x in rows if x["Asset Class"].lower()=="equity"),
                        "source_weight_sum_pct_rounded":sum(x["weight_pct"] or 0 for x in rows)}
results=[]
for pid,label in [("270051","IWMO"),("251882","SWDA")]:
 raw,rows,url,meta=fetch(pid,label);results.append(meta)
 if label=="IWMO":
  (OUT/"raw_csv"/"20260331.csv").write_text(raw,encoding="utf-8")
  total_mv=sum(mv_num(x) for x in rows)
  for x in rows:
   t=x["ticker"].upper();n=x["name"].upper()
   x["isin"]=ISIN_MAP.get("T:"+t) or ISIN_MAP.get("N:"+n) or ""
   x["source_weight_pct_rounded"]=x.get("weight_pct")
   x["weight_pct"]=100*mv_num(x)/total_mv if total_mv else 0.0
  doc={"downloaded_at":datetime.now(timezone.utc).isoformat(),"source_status":"official_blackrock_historical",
       "source_url":url,"as_of_date":"2026-03-31","weight_basis":"Market Value / total portfolio Market Value; rounded source Weight (%) retained separately","holdings":rows}
  (OUT/"snapshots"/"20260331.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding="utf-8")
 else:
  equities=[x for x in rows if x["Asset Class"].lower()=="equity" and mv_num(x)>0]
  total=sum(mv_num(x) for x in equities)
  for x in equities:
   t=x["ticker"].upper();n=x["name"].upper()
   x["isin"]=ISIN_MAP.get("T:"+t) or ISIN_MAP.get("N:"+n) or ""
   x["source_weight_pct_rounded"]=x.get("weight_pct")
   x["parent_weight_pct"]=100*mv_num(x)/total if total else 0.0
  doc={"downloaded_at":datetime.now(timezone.utc).isoformat(),"source_status":"official_blackrock_historical",
       "source_url":url,"as_of_date":"2026-03-31","weight_basis":"Market Value normalized across historical SWDA equity rows; rounded source Weight (%) retained separately","holdings":equities}
  (OUT/"parent_snapshots"/"20260331.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding="utf-8")
(Path("holdings/historical_snapshot_probe_20260331.json")).write_text(json.dumps({"generated_at":datetime.now(timezone.utc).isoformat(),"results":results},ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(results,ensure_ascii=False))
