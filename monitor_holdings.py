#!/usr/bin/env python3
"""Archive BlackRock IWMO holdings, changes, workbook and transparent momentum proxy."""
import csv, io, json
from datetime import datetime, timezone
from pathlib import Path
import requests

URLS=[
 "https://www.ishares.com/uk/individual/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf/latest-holdings.csv",
 "https://www.blackrock.com/uk/individual/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf/latest-holdings.csv",
]
API_URL="https://www.ishares.com/varnish-api/blk-one01-product-data/product-data/api/v2/get-product-data"
HEADERS={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36","Accept":"text/csv,application/json,*/*","Referer":"https://www.ishares.com/uk/individual/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf-iwmo"}
ROOT=Path("holdings"); SNAP=ROOT/"snapshots"; RAW=ROOT/"raw_csv"

def api_csv():
 # BlackRock's current product-data JSON plane; fallback IDs are product ID and known fund portfolio IDs.
 for pid in ("270051","270050","270052"):
  params={"appSubType":"ISHARES","appType":"PRODUCT_PAGE","component":"holdings.all","locale":"en_GB","portfolioId":pid,"targetSite":"uk-ishares","userType":"individual","excludeContent":"true"}
  try:
   r=requests.get(API_URL,params=params,headers=HEADERS,timeout=40);r.raise_for_status(); j=r.json()
   dp=j.get("componentsByNameMap",{}).get("holdings",{}).get("containersByNameMap",{}).get("all",{}).get("dataPointsByNameMap",{})
   cols={"Issuer Ticker":"ticker","Name":"issueName","Sector":"sectorName","Asset Class":"assetClass","Market Value":"marketValue","Weight (%)":"holdingPercent","Notional Value":"notionalValue","Nominal":"unitsHeld","ISIN":"isin","Market Currency":"currencyCode"}
   rows=[]
   n=max((len(dp.get(src,{}).get("value",[])) for src in cols.values()),default=0)
   if n<100: continue
   for i in range(n):
    rows.append({dst:(dp.get(src,{}).get("value",[])[i] if i<len(dp.get(src,{}).get("value",[])) else "") for dst,src in cols.items()})
   buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=list(cols));w.writeheader();w.writerows(rows)
   return buf.getvalue(),r.url
  except Exception as e: print("API attempt",pid,"failed:",e)
 return None

def rebalix_csv():
 try:
  import pandas as pd
  url="https://rebalix.com/api/etf/composizione?isin=IE00BP3QZ825&lang=en"
  r=requests.get(url,headers=HEADERS,timeout=60);r.raise_for_status()
  if not r.content.startswith(b"PK"): raise ValueError("Rebalix download did not return XLSX")
  x=pd.read_excel(io.BytesIO(r.content),sheet_name=0,header=None)
  # Detect the real column-header row (download contains a short metadata block).
  header_row=None
  for i in range(min(12,len(x))):
   vals=[str(v).strip().lower() for v in x.iloc[i].tolist()]
   if any("ticker" in v or "symbol" in v for v in vals) and any("weight" in v or "percent" in v or "%" in v for v in vals):
    header_row=i;break
  if header_row is None: raise ValueError("Unable to identify holdings columns in XLSX")
  df=pd.read_excel(io.BytesIO(r.content),sheet_name=0,header=header_row)
  df=df.dropna(how="all")
  # Keep the third-party source's native fields; normalize recognized fields for parser.
  cols={str(k).strip():k for k in df.columns}
  ticker_col=next((k for k in df.columns if any(x in str(k).lower() for x in ["ticker","symbol"])),None)
  weight_col=next((k for k in df.columns if any(x in str(k).lower() for x in ["weight","percent","%"])),None)
  name_col=next((k for k in df.columns if any(x in str(k).lower() for x in ["name","company","issuer"])),None)
  if ticker_col is None or weight_col is None: raise ValueError("XLSX columns not compatible")
  out=pd.DataFrame({"Issuer Ticker":df[ticker_col].astype(str),"Name":df[name_col].astype(str) if name_col is not None else "", "Weight (%)":df[weight_col]})
  out=out[out["Issuer Ticker"].str.len().between(1,20)]
  if len(out)<100: raise ValueError(f"Too few rows in fallback file: {len(out)}")
  buf=io.StringIO();out.to_csv(buf,index=False)
  return buf.getvalue(),url
 except Exception as e:
  print("Rebalix fallback failed:",repr(e));return None

def get_csv():
 errors=[]
 api=api_csv()
 if api:return api
 for url in URLS:
  try:
   r=requests.get(url,headers=HEADERS,timeout=45);r.raise_for_status()
   if "<html" in r.text[:500].lower() or not any(x in r.text for x in ["Weight (%)","Weight","Ticker"]): raise ValueError("not recognized holdings CSV")
   return r.text,url
  except Exception as e: errors.append(f"{url}: {e}")
 # Never silently publish third-party monthly data as a fresh BlackRock snapshot.
 raise RuntimeError("OFFICIAL SOURCE UNAVAILABLE: BlackRock API and iShares holdings CSV failed. "
                    "Rebalix fallback is intentionally disabled to protect data integrity. "
                    + "; ".join(errors))
def parse(text):
 lines=text.splitlines(); hidx=next((i for i,l in enumerate(lines) if ("Issuer Ticker" in l or "Ticker" in l) and ("Weight (%)" in l or "Weight" in l)),None)
 if hidx is None: raise ValueError("CSV header missing")
 rows=[]
 for raw in csv.DictReader(io.StringIO("\n".join(lines[hidx:]))):
  if not raw or not (raw.get("Issuer Ticker") or raw.get("Ticker") or raw.get("Symbol")): continue
  row={k:(v or "").strip().strip('"') for k,v in raw.items() if k}
  ticker=row.get("Issuer Ticker") or row.get("Ticker") or row.get("Symbol") or ""
  if ticker.lower().startswith(("total","fund")): continue
  try: row["weight_pct"]=float((row.get("Weight (%)") or row.get("Weight") or row.get("Portfolio Weight") or "").replace(",",""))
  except: row["weight_pct"]=None
  row.update(ticker=ticker,name=row.get("Name",""),isin=row.get("ISIN",""))
  rows.append(row)
 if len(rows)<100: raise ValueError(f"Too few rows: {len(rows)}")
 return rows

def key(r): return r.get("isin") or r.get("ticker") or r.get("name")
def pct(r): return r.get("weight_pct") or 0
def num(r,*fields):
 for field in fields:
  value=r.get(field)
  if value is None or value=="": continue
  try:return float(str(value).replace(",",""))
  except (TypeError,ValueError):continue
 return None
def is_equity(r):
 return (r.get("Asset Class") or r.get("assetClass") or "").strip().lower()=="equity"
def compare(old,new):
 a={key(r):r for r in old};b={key(r):r for r in new}
 common=a.keys()&b.keys()
 adds=[b[k] for k in b.keys()-a.keys()];removes=[a[k] for k in a.keys()-b.keys()];changes=[]
 quantity_changes=[];drift_rows=[];drift_base={}
 for k in common:
  before,after=a[k],b[k]
  delta=pct(after)-pct(before)
  if abs(delta)>=0.01:
   changes.append({"ticker":after.get("ticker"),"name":after.get("name"),"old_weight":pct(before),"new_weight":pct(after),"delta_pp":round(delta,4)})
  if not (is_equity(before) and is_equity(after)): continue
  q0=num(before,"Nominal","unitsHeld","units");q1=num(after,"Nominal","unitsHeld","units")
  mv0=num(before,"Market Value","marketValue");mv1=num(after,"Market Value","marketValue")
  if q0 is None or q1 is None or q0==0 or q1==0: continue
  dq=q1-q0
  trade_value=(dq*(mv1/q1)) if mv1 is not None else None
  if abs(dq)>max(0.0001,abs(q0)*1e-7):
   quantity_changes.append({"ticker":after.get("ticker"),"name":after.get("name"),"isin":key(after),"old_units":round(q0,6),"new_units":round(q1,6),"delta_units":round(dq,6),"delta_units_pct":round(dq/q0*100,4),"estimated_flow_value":round(trade_value,2) if trade_value is not None else None,"old_weight":pct(before),"new_weight":pct(after),"delta_weight_pp":round(delta,4),"note":"Variazione quantità: proxy di attività, da verificare per corporate action e operazioni tecniche"})
  if mv0 is not None and mv1 is not None and mv0>0 and mv1>0:
   old_unit_value=mv0/q0;new_unit_value=mv1/q1
   if old_unit_value>0:
    price_ratio=new_unit_value/old_unit_value
    drift_base[k]=max(0,pct(before))*price_ratio
    drift_rows.append({"holding_key":k,"ticker":after.get("ticker"),"name":after.get("name"),"old_weight":pct(before),"actual_weight":pct(after),"price_value_change_pct":round((price_ratio-1)*100,4),"expected_drift_weight_raw":drift_base[k]})
 changes.sort(key=lambda x:abs(x["delta_pp"]),reverse=True)
 quantity_changes.sort(key=lambda x:abs(x["estimated_flow_value"] or 0),reverse=True)
 base_total=sum(drift_base.values())
 actual_total=sum(max(0,pct(b[k])) for k in drift_base)
 adjusted=[]
 if base_total>0 and actual_total>0:
  for row in drift_rows:
   k=row.get("holding_key")
   if k is None:continue
   expected=drift_base[k]/base_total*100
   actual=max(0,pct(b[k]))/actual_total*100
   residual=actual-expected
   if abs(residual)>=0.01:
    adjusted.append({"ticker":row["ticker"],"name":row["name"],"expected_drift_weight":round(expected,4),"actual_weight_normalized":round(actual,4),"active_residual_pp":round(residual,4),"price_value_change_pct":row["price_value_change_pct"]})
 adjusted.sort(key=lambda x:abs(x["active_residual_pp"]),reverse=True)
 return {"added":sorted(adds,key=pct,reverse=True),"removed":sorted(removes,key=pct,reverse=True),"weight_changes":changes,"quantity_changes":quantity_changes,"drift_adjusted_weight_changes":adjusted,"quantity_change_count":len(quantity_changes),"drift_adjusted_count":len(adjusted),"drift_method":"Equity continuing holdings only; estimated unit value = Market Value / Nominal. Actual and drift-only weights normalized within the continuing matched equity cohort. Quantity changes can include corporate actions, not only trades."}

# Yahoo Finance exchange suffixes. The ISIN country prefix supplies the default
# primary-market venue; explicit overrides handle non-obvious listings/share classes.
YAHOO_SUFFIX={"CH":".SW","ES":".MC","GB":".L","SE":".ST","IT":".MI","DE":".DE",
 "NL":".AS","FR":".PA","DK":".CO","FI":".HE","IE":".IR","NO":".OL",
 "AT":".VI","BE":".BR","PT":".LS","JP":".T","AU":".AX","CA":".TO","HK":".HK","SG":".SI"}
YAHOO_OVERRIDES={
 # Foreign-domiciled issuers whose IWMO line is primarily traded in the US.
 "IE00BKVD2N49":"STX",
 "IE00BY7QL619":"JCI",
 "CH0044328745":"CB",
 "GB00BMVP7Y09":"RPRX",
 "CH0114405324":"GRMN",
 "NL0000687663":"AER",
 "GB00BDSFG982":"FTI",
 "NL0009434992":"LYB",
 # Correct European listing symbols.
 "NL0000226223":"STMMI.MI",
 "NL0006294274":"ENX.PA",
 "NL0015002SN0":"QIA.DE",
 # Canadian listings.
 "CA7392391016":"POW.TO",
 "CA39138C1068":"GWO.TO",
 "CA0977518616":"BBD-B.TO",
 "CA8787422044":"TECK-B.TO",
 "CA96467A2002":"WCP.TO",
 "CA0213611001":"ALA.TO",
 "CA1367178326":"CU.TO",
 "CA9611485090":"WN.TO",
 "CA21037X1345":"CSU.TO",
 # Hong Kong listings: Yahoo requires four-digit zero-padded exchange symbols.
 "KYG217651051":"0001.HK",      # CK Hutchison
 "HK0669013440":"0669.HK",      # Techtronic Industries
 "HK0019000162":"0019.HK",      # Swire Pacific A
 "KYG8187G1055":"1308.HK",      # SITC International
 "KYG9593A1040":"1997.HK",      # Wharf Real Estate
 "BMG2178K1009":"1038.HK",      # CK Infrastructure
 # Existing special cases.

 "CH0012032113":"RO.SW",       # Roche participation certificate
 "CH1216478797":"DSFIR.AS",     # DSM-Firmenich, Amsterdam line
 "IE00BF0L3536":"A5G.IR",       # AIB Group
 "IE00BD1RP616":"BIRG.IR",      # Bank of Ireland
 "IE0004906560":"KRZ.IR",       # Kerry Group
 "CH0198251305":"CCH.L",        # Coca-Cola HBC
 "NL0015002MS2":"MICC.AS",      # Magnum Ice Cream
 "SE0015811963":"INVE-B.ST",
 "SE0000242455":"SWED-A.ST",
 "SE0007100599":"SHB-A.ST",
 "SE0015961909":"HEXA-B.ST",
 "SE0000107203":"INDU-C.ST",
 "SE0000190126":"INDU-A.ST",
 "DK0010244508":"MAERSK-B.CO",
 "DK0010244425":"MAERSK-A.CO",
}
def yahoo_ticker(t, isin=None):
    isin=(isin or "").strip().upper()
    if isin in YAHOO_OVERRIDES: return YAHOO_OVERRIDES[isin]
    ticker=(t or "").strip().replace(" ","-")
    # BlackRock's terminal dot in BP. is not part of Yahoo's symbol.
    if ticker.endswith("."): ticker=ticker[:-1]
    suffix=YAHOO_SUFFIX.get(isin[:2],"")
    return ticker+suffix

def momentum_for(tickers):
 """Approximate MSCI-style momentum components on current holdings only.
 Uses 6/12m returns excluding latest month and 3y weekly volatility.
 Risk-free adjustment and parent-index universe z-scoring are unavailable; not official MSCI score.
 """
 result={}
 try:
  import numpy as np
  import yfinance as yf
  symbols=list(dict.fromkeys(yahoo_ticker(t) for t in tickers if t))
  data=yf.download(symbols,period="5y",interval="1d",auto_adjust=True,group_by="ticker",threads=True,progress=False)
  if data.empty:return result
  raw={}
  for sym in symbols:
   try:
    close=data[sym]["Close"].dropna() if len(symbols)>1 else data["Close"].dropna()
    if len(close)<148:continue
    endp=close.iloc[-22] # approximately T-1 month
    p6=close.iloc[-148] if len(close)>=148 else None
    p12=close.iloc[-274] if len(close)>=274 else None
    ret6=float(endp/p6-1) if p6 is not None else None
    ret12=float(endp/p12-1) if p12 is not None else None
    weekly=close.resample("W-FRI").last().dropna().pct_change().dropna()
    vol3=float(weekly.iloc[-156:].std()*52**0.5) if len(weekly)>=156 else None
    ra6=ret6/vol3 if ret6 is not None and vol3 and vol3>0 else None
    ra12=ret12/vol3 if ret12 is not None and vol3 and vol3>0 else None
    raw[sym]={"momentum_6m_pct":round(ret6*100,2) if ret6 is not None else None,
     "momentum_12m_pct":round(ret12*100,2) if ret12 is not None else None,
     "volatility_3y_weekly_pct":round(vol3*100,2) if vol3 is not None else None,
     "risk_adjusted_6m":ra6,"risk_adjusted_12m":ra12,"momentum_data_date":str(close.index[-22].date())}
   except Exception:continue
  def zvals(field):
   vals={k:v[field] for k,v in raw.items() if v.get(field) is not None}
   if len(vals)<2:return {k:0.0 for k in vals}
   mean=float(np.mean(list(vals.values())));std=float(np.std(list(vals.values()),ddof=0))
   return {k:((v-mean)/std if std else 0.0) for k,v in vals.items()}
  z6=zvals("risk_adjusted_6m");z12=zvals("risk_adjusted_12m")
  combined={k:(0.5*z6[k]+0.5*z12[k] if k in z12 else z6[k]) for k in raw if k in z6}
  if combined:
   mean=float(np.mean(list(combined.values())));std=float(np.std(list(combined.values()),ddof=0))
   for k,v in combined.items():
    z=max(-3,min(3,(v-mean)/std if std else 0));score=1+z if z>0 else 1/(1-z)
    raw[k].update({"momentum_z":round(z,4),"momentum_proxy":round(score,4),"momentum_method_used":"6m+12m" if k in z12 else "6m_only"})
  result=raw
 except Exception as e:print("Momentum fetch unavailable:",repr(e))
 return result

def write_workbook(snapshot,snapshots,mom):
 import pandas as pd
 current=pd.DataFrame(snapshot["holdings"])
 current["yahoo_symbol"]=[yahoo_ticker(r.get("ticker"),r.get("isin")) for r in snapshot["holdings"]]
 for field in ["momentum_6m_pct","momentum_12m_pct","volatility_3y_weekly_pct","momentum_z","momentum_proxy","momentum_method_used","momentum_data_date"]:
  current[field]=current["yahoo_symbol"].map(lambda s:mom.get(s,{}).get(field))
 current["momentum_rank"]=current["momentum_proxy"].rank(ascending=False,method="min")
 ch=snapshot.get("changes",{})
 hist=[{"date":s.get("downloaded_at","")[:10],"snapshot_timestamp":s.get("downloaded_at",""),"source_status":s.get("source_status","legacy_unverified"),"source_url":s.get("source_url",""),"ticker":r.get("ticker"),"isin":r.get("isin"),"name":r.get("name"),"weight_pct":r.get("weight_pct"),"sector":r.get("Sector")} for s in snapshots for r in s.get("holdings",[])]
 hist=pd.DataFrame(hist)
 official_hist=hist[hist["source_status"]=="official_blackrock"] if not hist.empty else pd.DataFrame()
 pivot=official_hist.pivot_table(index=["ticker","isin","name"],columns="date",values="weight_pct",aggfunc="last").reset_index() if not official_hist.empty else pd.DataFrame()
 method=pd.DataFrame([["Holdings source","Current holdings from BlackRock/iShares API; legacy Rebalix files retained as unverified third-party history"],["Momentum universe","Only current IWMO equity holdings with usable Yahoo Finance history; not the MSCI World Parent universe"],["6m momentum","Adjusted-price return from approximately 148 to 22 trading sessions before the latest observation (excludes roughly one month)"],["12m momentum","Adjusted-price return from approximately 274 to 22 trading sessions before the latest observation (excludes roughly one month)"],["Volatility","Annualized standard deviation of weekly Friday returns over up to 156 weeks (3 years)"],["Risk adjustment","Available 6m and 12m returns divided by the same trailing 3-year weekly volatility; if 12m is missing, use 6m alone per MSCI methodology"],["Proxy score","Within-current-holdings z-scores of risk-adjusted 6m and 12m returns, averaged 50/50 when both exist; 6m-only when 12m is missing; final standardization, +/-3 winsorization and transformation; NOT official MSCI score"],["Risk-free rate","Not deducted: local risk-free series are not integrated"],["Ranking","Rank is calculated only among current IWMO equities with valid proxy data; not a Parent-index selection rank"],["History","Raw history preserves third-party snapshots with source labels; weight-history pivot includes only verified BlackRock snapshots"],["Limitations","Yahoo ticker matching, missing series, cross-currency effects, survivorship/selection bias and no historical Parent constituents or weights"],["Snapshot",snapshot.get("downloaded_at","")]],columns=["Item","Definition / limitation"])
 out=ROOT/"IWMO_holdings_history.xlsx"
 with pd.ExcelWriter(out,engine="openpyxl") as w:
  current.to_excel(w,index=False,sheet_name="Current holdings")
  hist.to_excel(w,index=False,sheet_name="Daily raw history")
  pivot.to_excel(w,index=False,sheet_name="Weight history")
  pd.DataFrame(ch.get("added",[])).to_excel(w,index=False,sheet_name="Added")
  pd.DataFrame(ch.get("removed",[])).to_excel(w,index=False,sheet_name="Removed")
  pd.DataFrame(ch.get("weight_changes",[])).to_excel(w,index=False,sheet_name="Weight changes")
  pd.DataFrame(ch.get("quantity_changes",[])).to_excel(w,index=False,sheet_name="Quantity changes")
  pd.DataFrame(ch.get("drift_adjusted_weight_changes",[])).to_excel(w,index=False,sheet_name="Drift adjusted")
  method.to_excel(w,index=False,sheet_name="Momentum method")
  for ws in w.book.worksheets:
   ws.freeze_panes="A2";ws.auto_filter.ref=ws.dimensions
   for col in ws.columns:
    letter=col[0].column_letter;maxlen=max((len(str(c.value or "")) for c in col[:250]),default=10)
    ws.column_dimensions[letter].width=min(max(maxlen+2,12),38)
 return out

def fetch_historical_blackrock_20251231():
 """Fetch official iShares historical holdings for 2025-12-31."""
 import pandas as pd
 # Preferred route: BlackRock's product-document API, which can return a historical workbook.
 doc_url="https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document"
 params={"appType":"PRODUCT_PAGE","appSubType":"ISHARES","targetSite":"uk-ishares",
         "locale":"en_GB","portfolioId":"270051","userType":"individual",
         "asOfDate":"20251231","component":"holdings"}
 try:
  rr=requests.get(doc_url,params=params,headers=HEADERS,timeout=60)
  print("Historical workbook endpoint:",rr.status_code,rr.headers.get("content-type"),len(rr.content),rr.url)
  if rr.status_code==200 and "text/csv" in rr.headers.get("content-type","").lower():
   historical_text=rr.content.decode("utf-8-sig",errors="replace")
   preview="\\n".join(historical_text.splitlines()[:8])
   print("Historical CSV preview:",preview[:1200])
   hist_df=pd.read_csv(io.StringIO(historical_text),skiprows=2).dropna(how="all")
   historical_rows=[]
   for _,v in hist_df.iterrows():
    ticker=str(v.get("Ticker") or "").strip()
    if not ticker or ticker.lower()=="nan": continue
    try: weight=float(str(v.get("Weight (%)")).replace(",","").replace("%","").strip())
    except Exception: weight=None
    historical_rows.append({"ticker":ticker,"name":str(v.get("Name") or "").strip(),
      "Sector":str(v.get("Sector") or "").strip(),"Asset Class":str(v.get("Asset Class") or "").strip(),
      "Market Value":v.get("Market Value"),"Weight (%)":weight,"weight_pct":weight,
      "Notional Value":v.get("Notional Value"),"Nominal":v.get("Shares"),
      "Price":v.get("Price"),"Location":v.get("Location"),"Exchange":v.get("Exchange"),
      "Market Currency":v.get("Market Currency"),"isin":""})
   weight_sum=sum(pct(x) for x in historical_rows)
   market_value_sum=sum(float(str(x.get("Market Value") or 0).replace(",","")) for x in historical_rows
                        if str(x.get("Market Value") or "").replace(",","").replace(".","",1).isdigit())
   weight_basis="reported_weight"
   if not (95<=weight_sum<=105) and market_value_sum>0:
    for x in historical_rows:
     try:
      mv=float(str(x.get("Market Value") or 0).replace(",",""))
      x["weight_pct_reported"]=x.get("weight_pct")
      x["weight_pct"]=100*mv/market_value_sum
      x["weight_basis"]="market_value_normalized_to_listed_holdings"
     except Exception:
      x["weight_pct"]=0.0
    weight_basis="market_value_normalized_to_listed_holdings"
   print("Historical CSV parsed diagnostics:",len(historical_rows),"reported weight sum",round(weight_sum,4),
         "market value sum",round(market_value_sum,2),"weight basis",weight_basis,
         "first tickers",[x["ticker"] for x in historical_rows[:5]],
         "reported samples",[x.get("weight_pct_reported",x.get("weight_pct")) for x in historical_rows[:12]])
   if len(historical_rows)>=100 and (95<=weight_sum<=105 or market_value_sum>0):
    print("Historical BlackRock CSV parsed:",len(historical_rows),"rows; weight basis",weight_basis)
    return historical_rows,rr.url,{"source":"BlackRock product-document historical CSV","as_of_date":"2025-12-31",
       "preview":preview[:1200],"reported_weight_sum_pct":round(weight_sum,4),
       "market_value_sum":round(market_value_sum,2),"weight_basis":weight_basis}
  if rr.status_code==200 and rr.content.startswith(b"PK"):
   book=pd.ExcelFile(io.BytesIO(rr.content))
   print("Historical workbook sheets:",book.sheet_names)
   for sheet in book.sheet_names:
    raw_df=pd.read_excel(io.BytesIO(rr.content),sheet_name=sheet,header=None)
    for header_row in range(min(25,len(raw_df))):
     vals=[str(v).strip().lower() for v in raw_df.iloc[header_row].tolist()]
     if any("issuer ticker" in v or v=="ticker" for v in vals) and any("weight" in v for v in vals):
      df=pd.read_excel(io.BytesIO(rr.content),sheet_name=sheet,header=header_row).dropna(how="all")
      cols={str(c).strip().lower():c for c in df.columns}
      def col(*needles):
       return next((v for k,v in cols.items() if any(n in k for n in needles)),None)
      tc=col("issuer ticker","ticker"); nc=col("name","security name"); sc=col("sector")
      ac=col("asset class"); wc=col("weight"); ic=col("isin")
      if tc is None or wc is None: continue
      rows=[]
      for _,v in df.iterrows():
       ticker=str(v.get(tc) or "").strip()
       if not ticker or ticker.lower() in ("nan","total"): continue
       try: weight=float(str(v.get(wc)).replace(",","").replace("%","").strip())
       except Exception: weight=None
       name=str(v.get(nc) or "").strip() if nc else ""
       isin=str(v.get(ic) or "").strip() if ic else ""
       rows.append({"ticker":ticker,"name":name,"sector":str(v.get(sc) or "").strip() if sc else "",
                    "asset_class":str(v.get(ac) or "").strip() if ac else "",
                    "isin":isin,"weight_pct":weight,"Issuer Ticker":ticker,
                    "Name":name,"Weight (%)":weight,"ISIN":isin})
      if len(rows)>=100:
       print("Historical workbook holdings parsed:",sheet,len(rows))
       return rows,rr.url,{"source":"BlackRock historical holdings workbook","sheet":sheet,"as_of_date":"2025-12-31"}
 except Exception as e:
  print("Historical workbook endpoint failed:",repr(e))
 # Legacy AJAX endpoints are tried only as a fallback; current iShares pages may return HTML here.
 bases=[
  "https://www.ishares.com/uk/professionals/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf",
  "https://www.ishares.com/uk/professionals/en/products/270051/ishares-msci-world-momentum-factor-ucits-etf",
  "https://www.ishares.com/uk/individual/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf",
  "https://www.ishares.com/uk/individual/en/products/270051/ishares-msci-world-momentum-factor-ucits-etf",
 ]
 attempts=[]
 for base in bases:
  for endpoint in ("1467271812596.ajax","1506575576011.ajax"):
   url=base+"/"+endpoint
   for q in ({"fileType":"json","tab":"all","asOfDate":"20251231"},
             {"fileType":"csv","fileName":"IWMO_holdings","dataType":"fund","asOfDate":"20251231"}):
    try:
     r=requests.get(url,params=q,headers=HEADERS,timeout=45)
     attempts.append((r.status_code,r.headers.get("content-type",""),r.url,r.text[:80].replace("\n"," ")))
     if r.status_code!=200 or len(r.content)<1000: continue
     if q["fileType"]=="json":
      try: payload=r.json()
      except Exception: continue
      items=payload.get("aaData",[])
      if len(items)<100: continue
      fields=["Issuer Ticker","Name","Sector","Asset Class","Market Value","Weight (%)",
              "Notional Value","Nominal","CUSIP","ISIN","SEDOL","Price","Location",
              "Exchange","Market Currency","FX Rate","Maturity"]
      rows=[]
      for item in items:
       if len(item)<17: continue
       row={}
       for i,name in enumerate(fields):
        value=item[i]
        if isinstance(value,dict): value=value.get("raw",value.get("formatted",""))
        row[name]=value
       row.update(ticker=str(row.get("Issuer Ticker") or "").strip(),
                  name=str(row.get("Name") or "").strip(),isin=str(row.get("ISIN") or "").strip())
       try: row["weight_pct"]=float(str(row.get("Weight (%)") or "").replace(",",""))
       except Exception: row["weight_pct"]=None
       rows.append(row)
      if len(rows)>=100: return rows,r.url,payload
     else:
      try: rows=parse(r.text)
      except Exception: continue
      head=" ".join(r.text.splitlines()[:8]).lower()
      if "2025" in head or "31 dec" in head or "31/dec" in head:
       return rows,r.url,{"source":"historical_csv","header":head[:500]}
    except Exception as e: attempts.append(("error",str(e),url,""))
 print("Historical endpoint diagnostics:",attempts[-12:])
 raise RuntimeError("No verifiable official iShares holdings response for 2025-12-31")

def main():
 raw,url=get_csv()
 if not any(host in url.lower() for host in ("ishares.com","blackrock.com")):
  raise RuntimeError(f"Refusing non-BlackRock holdings source: {url}")
 holdings=parse(raw);now=datetime.now(timezone.utc);stamp=now.strftime("%Y%m%d_%H%M%S")
 SNAP.mkdir(parents=True,exist_ok=True);RAW.mkdir(parents=True,exist_ok=True)
 (RAW/f"{stamp}.csv").write_text(raw,encoding="utf-8")
 snapshot={"downloaded_at":now.isoformat(),"source_url":url,"source_status":"official_blackrock","ticker":"IWMO","isin":"IE00BP3QZ825","count":len(holdings),"holdings":holdings}
 # Independently retrieve the exact official year-end baseline requested for the audit.
 baseline=None
 try:
  old_holdings,old_url,old_payload=fetch_historical_blackrock_20251231()
  baseline={"as_of_date":"2025-12-31","downloaded_at":now.isoformat(),"source_url":old_url,
            "source_status":"official_blackrock_historical","ticker":"IWMO","isin":"IE00BP3QZ825",
            "count":len(old_holdings),"weight_basis":old_payload.get("weight_basis","reported_weight"),
            "reported_weight_sum_pct":old_payload.get("reported_weight_sum_pct"),
            "holdings":old_holdings}
  (SNAP/"20251231.json").write_text(json.dumps(baseline,ensure_ascii=False,indent=2))
  buf=io.StringIO();writer=csv.DictWriter(buf,fieldnames=list(old_holdings[0].keys()));writer.writeheader();writer.writerows(old_holdings)
  (RAW/"20251231.csv").write_text(buf.getvalue(),encoding="utf-8")
  def norm_ticker(r):
   return "".join(ch for ch in str(r.get("ticker") or "").upper() if ch.isalnum())
  def norm_name(r):
   return "".join(ch for ch in str(r.get("name") or "").upper() if ch.isalnum())
  new_isin={str(x.get("isin") or "").upper():x for x in holdings if x.get("isin")}
  new_ticker={norm_ticker(x):x for x in holdings if norm_ticker(x)}
  new_name={norm_name(x):x for x in holdings if norm_name(x)}
  used_new=set();used_old=set();pairs=[];match_methods={"isin":0,"ticker":0,"name":0}
  for old_row in old_holdings:
   isin=str(old_row.get("isin") or "").upper()
   match=new_isin.get(isin) if isin else None
   method="isin" if match else None
   if match is None:
    match=new_ticker.get(norm_ticker(old_row));method="ticker" if match else None
   if match is None:
    match=new_name.get(norm_name(old_row));method="name" if match else None
   if match is not None and id(match) not in used_new:
    pairs.append((old_row,match));used_old.add(id(old_row));used_new.add(id(match));match_methods[method]+=1
  old_only=[x for x in old_holdings if id(x) not in used_old]
  new_only=[x for x in holdings if id(x) not in used_new]
  retained_weight=sum(pct(new_row) for _,new_row in pairs)
  entrant_weight=sum(pct(x) for x in new_only)
  old_weight=sum(pct(x) for x in old_only)
  baseline_comparison={
   "baseline_date":"2025-12-31","current_date":now.date().isoformat(),
   "baseline_source":"official_iShares_BlackRock","matching_key":"ISIN when available; ticker fallback because historical CSV omits ISIN; normalized name as last fallback",
   "match_methods":match_methods,
   "baseline_holdings":len(old_holdings),"current_holdings":len(holdings),
   "retained_count":len(pairs),"exited_count":len(old_only),"new_entry_count":len(new_only),
   "current_weight_in_retained_pct":round(retained_weight,4),
   "current_weight_in_new_entries_pct":round(entrant_weight,4),
   "baseline_weight_in_exited_holdings_pct":round(old_weight,4),
   "retained":[{"ticker":new_row.get("ticker"),"name":new_row.get("name"),"isin":new_row.get("isin"),"old_weight_pct":pct(old_row),"current_weight_pct":pct(new_row),"delta_pp":round(pct(new_row)-pct(old_row),4),"match_method":("isin" if old_row.get("isin") and old_row.get("isin")==new_row.get("isin") else "ticker/name fallback")} for old_row,new_row in pairs],
   "exited":[{"ticker":x.get("ticker"),"name":x.get("name"),"isin":x.get("isin"),"old_weight_pct":pct(x)} for x in old_only],
   "new_entries":[{"ticker":x.get("ticker"),"name":x.get("name"),"isin":x.get("isin"),"current_weight_pct":pct(x)} for x in new_only]
  }
  baseline_comparison["retained"].sort(key=lambda x:x["current_weight_pct"],reverse=True)
  baseline_comparison["exited"].sort(key=lambda x:x["old_weight_pct"],reverse=True)
  baseline_comparison["new_entries"].sort(key=lambda x:x["current_weight_pct"],reverse=True)
  snapshot["comparison_to_2025_12_31"]=baseline_comparison
  print("Historical BlackRock baseline acquired: 2025-12-31",len(old_holdings),"holdings")
 except Exception as e:
  print("Historical BlackRock baseline acquisition failed:",repr(e))
 path=SNAP/f"{stamp}.json"
 # Compare only with the most recent prior snapshot explicitly verified as BlackRock/iShares.
 # Legacy snapshots without source_status (including Rebalix archives) are retained but never used as a baseline.
 official_files=[]
 for candidate in sorted(SNAP.glob("*.json")):
  if candidate==path: continue
  try:
   prior=json.loads(candidate.read_text(encoding="utf-8"))
   source=(prior.get("source_url") or "").lower()
   if prior.get("source_status")=="official_blackrock" and ("ishares.com" in source or "blackrock.com" in source):
    official_files.append((candidate,prior))
  except Exception: continue
 previous=official_files[-1][1] if official_files else None
 diff=compare(previous["holdings"],holdings) if previous else {"added":[],"removed":[],"weight_changes":[]}
 snapshot["comparison_date"]=previous.get("downloaded_at") if previous else None
 snapshot["comparison_status"]="compared_with_previous_official" if previous else "first_official_snapshot"
 snapshot["changes"]=diff
 path.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2))
 (ROOT/"latest.json").write_text(json.dumps(snapshot,ensure_ascii=False,indent=2))
 report={"as_of":now.isoformat(),"source":url,"source_status":"official_blackrock","previous_snapshot":snapshot["comparison_date"],"comparison_status":snapshot["comparison_status"],"holding_count":len(holdings),"composition_changed":bool(diff["added"] or diff["removed"]),"added":[{"ticker":r.get("ticker"),"name":r.get("name"),"weight":pct(r)} for r in diff["added"]],"removed":[{"ticker":r.get("ticker"),"name":r.get("name"),"weight":pct(r)} for r in diff["removed"]],"weight_changes":diff["weight_changes"],"quantity_changes":diff.get("quantity_changes",[]),"drift_adjusted_weight_changes":diff.get("drift_adjusted_weight_changes",[]),"quantity_change_count":diff.get("quantity_change_count",0),"drift_adjusted_count":diff.get("drift_adjusted_count",0),"drift_method":diff.get("drift_method","Not available")}
 (ROOT/"changes.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print("Fetching approximate momentum metrics for constituents…")
 equity_holdings=[r for r in holdings if (r.get("Asset Class") or r.get("assetClass") or "").strip().lower()=="equity"]
 mom=momentum_for([yahoo_ticker(r.get("ticker"),r.get("isin")) for r in equity_holdings])
 for r in holdings:
  ys=yahoo_ticker(r.get("ticker"),r.get("isin"));r["yahoo_symbol"]=ys
  m=mom.get(ys,{});r.update(m)
  r["yahoo_history_status"]=("available" if m.get("momentum_6m_pct") is not None and m.get("momentum_12m_pct") is not None and m.get("volatility_3y_weekly_pct") is not None else ("six_month_only" if m.get("momentum_6m_pct") is not None and m.get("volatility_3y_weekly_pct") is not None else ("partial_history" if m.get("momentum_6m_pct") is not None or m.get("momentum_12m_pct") is not None else "not_returned_by_yahoo")))
 ranked=sorted([(r.get("momentum_proxy"),r) for r in holdings if r.get("momentum_proxy") is not None],reverse=True,key=lambda x:x[0])
 for rank,(_,r) in enumerate(ranked,1):r["momentum_rank"]=rank
 snapshot["momentum_note"]="Yahoo-derived proxy on current IWMO holdings only; 6m-only fallback when 12m is missing; not official MSCI score."
 snapshot["momentum_coverage"]=len(mom);snapshot["momentum"]=mom
 snapshot["yahoo_symbol_mapping"]={"method":"ISIN country suffix with explicit primary-listing overrides","source_reference":"Yahoo Finance exchange suffix table","mapped_equities":len(equity_holdings),"history_available":sum(1 for r in equity_holdings if r.get("yahoo_history_status")=="available"),"six_month_only":sum(1 for r in equity_holdings if r.get("yahoo_history_status")=="six_month_only"),"partial_history":sum(1 for r in equity_holdings if r.get("yahoo_history_status")=="partial_history"),"no_history_returned":sum(1 for r in equity_holdings if r.get("yahoo_history_status")=="not_returned_by_yahoo")}
 (ROOT/"yahoo_symbol_map.json").write_text(json.dumps([{"ticker":r.get("ticker"),"name":r.get("name"),"isin":r.get("isin"),"yahoo_symbol":r.get("yahoo_symbol"),"weight_pct":r.get("weight_pct"),"history_status":r.get("yahoo_history_status"),"momentum_method_used":r.get("momentum_method_used"),"momentum_rank":r.get("momentum_rank")} for r in equity_holdings],ensure_ascii=False,indent=2))
 path.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2));(ROOT/"latest.json").write_text(json.dumps(snapshot,ensure_ascii=False,indent=2))
 all_snaps=[json.loads(p.read_text()) for p in sorted(SNAP.glob("*.json"))]
 write_workbook(snapshot,all_snaps,mom)
 print(f"Archived {len(holdings)} holdings in {path.name}; momentum data for {len(mom)} equity symbols; {len(diff['added'])} additions, {len(diff['removed'])} removals.")
if __name__=="__main__":main()
