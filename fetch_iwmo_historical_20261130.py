#!/usr/bin/env python3
"""Retrieve the official BlackRock IWMO holdings snapshot as of 2026-11-30."""
import io,json,re
from pathlib import Path
from datetime import datetime,timezone
import pandas as pd
import requests
from monitor_holdings import HEADERS

ASOF="20261130"
ASOF_DISPLAY="2026-11-30"
BASE="https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document"
OUT=Path("holdings")
(OUT/"snapshots").mkdir(parents=True,exist_ok=True)
(OUT/"raw_csv").mkdir(parents=True,exist_ok=True)

def norm(x):
    return re.sub(r"[^A-Z0-9]","",str(x or "").upper())

def market_value(row):
    try:return float(str(row.get("Market Value") or "").replace(",","").strip())
    except:return 0.0

# Historical BlackRock CSVs may omit ISIN. Enrich only from exact ticker/name
# matches or an unambiguous ticker in already archived/current holdings.
isin_by_tn={}
ticker_isins={}
for path in [OUT/"parent_universe.json",OUT/"latest.json",OUT/"snapshots"/"20260930.json"]:
    if not path.exists():continue
    try:doc=json.loads(path.read_text(encoding="utf-8"))
    except Exception:continue
    for x in doc.get("holdings",[]):
        ticker=norm(x.get("ticker") or x.get("Ticker"))
        name=norm(x.get("name") or x.get("Name"))
        isin=str(x.get("isin") or x.get("ISIN") or "").strip().upper()
        if not isin:continue
        if ticker and name:isin_by_tn[ticker+"|"+name]=isin
        if ticker:ticker_isins.setdefault(ticker,set()).add(isin)

url=BASE
params={"appType":"PRODUCT_PAGE","appSubType":"ISHARES","targetSite":"uk-ishares",
        "locale":"en_GB","portfolioId":"270051","userType":"individual",
        "asOfDate":ASOF,"component":"holdings"}
r=requests.get(url,params=params,headers=HEADERS,timeout=90)
r.raise_for_status()
content_type=r.headers.get("content-type","").lower()
if "text/csv" not in content_type:
    raise RuntimeError(f"Expected CSV, got {content_type}: {r.text[:300]}")
raw=r.content.decode("utf-8-sig",errors="replace")
preview="\n".join(raw.splitlines()[:3])
if ASOF_DISPLAY not in preview:
    raise RuntimeError(f"BlackRock did not confirm {ASOF_DISPLAY}: {preview}")
df=pd.read_csv(io.StringIO(raw),skiprows=2).dropna(how="all")
rows=[]
for _,v in df.iterrows():
    ticker=str(v.get("Ticker") or "").strip()
    if not ticker:continue
    name=str(v.get("Name") or "").strip()
    exchange=str(v.get("Exchange") or "").strip()
    isin=str(v.get("ISIN") or "").strip().upper()
    if not isin:
        isin=isin_by_tn.get(norm(ticker)+"|"+norm(name),"")
    if not isin and len(ticker_isins.get(norm(ticker),set()))==1:
        isin=next(iter(ticker_isins[norm(ticker)]))
    try:reported=float(str(v.get("Weight (%)") or "").replace(",","").strip())
    except:reported=None
    rows.append({"ticker":ticker,"name":name,"isin":isin,
        "Sector":str(v.get("Sector") or "").strip(),
        "Asset Class":str(v.get("Asset Class") or "").strip(),
        "Market Value":market_value(v),"source_weight_pct_rounded":reported,
        "weight_pct_reported":reported,
        "Nominal":str(v.get("Quantity") or v.get("Nominal") or ""),
        "Price":str(v.get("Price") or ""),
        "Location":str(v.get("Location") or ""),
        "Exchange":exchange,"Market Currency":str(v.get("Market Currency") or "")})
if len(rows)<100:raise RuntimeError(f"Only {len(rows)} holdings parsed")
total_mv=sum(x["Market Value"] for x in rows)
if total_mv<=0:raise RuntimeError("BlackRock holdings have no positive market value")
for x in rows:x["weight_pct"]=100*x["Market Value"]/total_mv
doc={"downloaded_at":datetime.now(timezone.utc).isoformat(),
     "source_status":"official_blackrock_historical",
     "source_url":r.url,"as_of_date":"2026-11-30",
     "weight_basis":"Market Value / total portfolio Market Value; rounded source Weight (%) retained separately",
     "reported_weight_sum_pct":sum(x["weight_pct_reported"] or 0 for x in rows),
     "market_value_sum":total_mv,
     "isin_mapped_count":sum(1 for x in rows if x["isin"]),
     "holdings":rows}
(OUT/"snapshots"/"20261130.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding="utf-8")
(OUT/"raw_csv"/"20261130.csv").write_text(raw,encoding="utf-8")
summary={"as_of_date":doc["as_of_date"],"rows":len(rows),
         "equity_rows":sum(1 for x in rows if x["Asset Class"].lower()=="equity"),
         "isin_mapped_count":doc["isin_mapped_count"],
         "weight_sum_pct":sum(x["weight_pct"] for x in rows),
         "equity_weight_pct":sum(x["weight_pct"] for x in rows if x["Asset Class"].lower()=="equity"),
         "source_weight_sum_pct_rounded":doc["reported_weight_sum_pct"],
         "source_url":r.url}
print(json.dumps(summary,ensure_ascii=False))
