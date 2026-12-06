#!/usr/bin/env python3
"""Historical point-in-time reconstruction of MSCI World Momentum using SWDA proxy holdings."""
import csv, io, json, math, re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import requests
import pandas as pd
import numpy as np
import yfinance as yf
from monitor_holdings import HEADERS, yahoo_ticker, YAHOO_OVERRIDES
from riskfree import load_local_rate_series, risk_free_for_location

AS_OF = "2026-11-30"
SWDA_PRODUCT_ID = "251882"
IWMO_SNAPSHOT = Path("holdings/snapshots/20261130.json")
PREVIOUS_SNAPSHOT = Path("holdings/snapshots/20260930.json")
CURRENT_PARENT = Path("holdings/parent_universe.json")
OUT_JSON = Path("holdings/review_nov2026.json")
OUT_CSV = Path("holdings/review_nov2026.csv")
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
    current=json.loads(CURRENT_PARENT.read_text(encoding="utf-8"))
    isin_by_tn={}
    for item in current.get("holdings",[]):
        if item.get("isin"):
            isin_by_tn[normalized_name(item.get("ticker"))+"|"+normalized_name(item.get("name"))]=str(item.get("isin")).strip().upper()
    rows=[]
    for _,v in df.iterrows():
        ticker=str(v.get("Ticker") or "").strip()
        asset=str(v.get("Asset Class") or "").strip()
        if not ticker or asset.lower()!="equity":
            continue
        try: mv=float(str(v.get("Market Value")).replace(",","").strip())
        except Exception: mv=0.0
        if mv<=0: continue
        name=str(v.get("Name") or "").strip()
        isin=str(v.get("ISIN") or "").strip().upper() or isin_by_tn.get(normalized_name(ticker)+"|"+normalized_name(name),"")
        rows.append({"ticker":ticker,"isin":isin,"name":name,
                     "sector":str(v.get("Sector") or "").strip(),"asset_class":asset,
                     "market_value":mv,"location":str(v.get("Location") or "").strip(),
                     "exchange":str(v.get("Exchange") or "").strip(),
                     "market_currency":str(v.get("Market Currency") or "").strip()})
    # Deduplicate repeated lines by ISIN; keep different share classes/listings distinct.
    dedup={}
    for x in rows:
        key=x.get("isin") or (x["ticker"].upper()+"|"+normalized_name(x["name"]))
        if key in dedup:
            dedup[key]["market_value"]+=x["market_value"]
        else:
            dedup[key]=x
    rows=list(dedup.values())
    if len(rows)<800:
        raise RuntimeError(f"Only {len(rows)} SWDA equities returned")
    total=sum(x["market_value"] for x in rows)
    for x in rows:
        x["parent_weight_pct"]=100*x["market_value"]/total
    return rows, r.url, {"as_of_date":as_of,"row_count":len(rows),"market_value_sum":total,
                         "weight_basis":"Market Value normalized across historical SWDA equity rows","unique_isin_count":sum(1 for x in rows if x.get("isin")),"missing_isin_count":sum(1 for x in rows if not x.get("isin")),
                         "csv_reported_weight_sum":float(pd.to_numeric(df.get("Weight (%)"),errors="coerce").sum())}

def normalized_name(x):
    return re.sub(r"[^A-Z0-9]","",str(x or "").upper())

def security_key(row):
    isin=str(row.get("isin") or row.get("ISIN") or "").strip().upper()
    if isin:
        return "ISIN:"+isin
    ticker=normalized_name(row.get("ticker") or row.get("Issuer Ticker"))
    exchange=normalized_name(row.get("exchange") or row.get("Exchange"))
    name=normalized_name(row.get("name") or row.get("Name"))
    if ticker and exchange:
        return "TICKEREX:"+ticker+"|"+exchange
    if ticker and name:
        return "TICKERNAME:"+ticker+"|"+name
    if ticker:
        return "TICKER:"+ticker
    return "NAME:"+name

def alias_keys(row):
    isin=str(row.get("isin") or row.get("ISIN") or "").strip().upper()
    ticker=normalized_name(row.get("ticker") or row.get("Issuer Ticker"))
    exchange=normalized_name(row.get("exchange") or row.get("Exchange"))
    name=normalized_name(row.get("name") or row.get("Name"))
    keys=[]
    if isin: keys.append("ISIN:"+isin)
    if ticker and exchange: keys.append("TICKEREX:"+ticker+"|"+exchange)
    # Never use a generic ticker-only alias: the same ticker can identify
    # unrelated issuers on different exchanges (e.g. ROP, MRK).
    # If ISIN and ticker+exchange do not match, use only an exact unique name.
    if name: keys.append("NAME:"+name)
    return keys

def build_alias_index(items):
    aliases={}
    for item in items:
        canonical=security_key(item)
        for alias in alias_keys(item):
            if alias not in aliases:
                aliases[alias]=canonical
            elif aliases[alias]!=canonical:
                aliases[alias]=None
    return aliases

def resolve_key(row, alias_index):
    # Prefer exact ISIN. Without an ISIN, require an exact ticker+exchange
    # or exact company-name alias; never use ticker-only fallback.
    isin=str(row.get("isin") or row.get("ISIN") or "").strip().upper()
    if isin:
        return alias_index.get("ISIN:"+isin)
    ticker=normalized_name(row.get("ticker") or row.get("Issuer Ticker"))
    exchange=normalized_name(row.get("exchange") or row.get("Exchange"))
    name=normalized_name(row.get("name") or row.get("Name"))
    if ticker and exchange:
        return alias_index.get("TICKEREX:"+ticker+"|"+exchange)
    if name:
        return alias_index.get("NAME:"+name)
    return None

def holdings_by_security(items):
    result={}
    for x in items:
        key=security_key(x)
        if key not in result:
            result[key]=dict(x)
            result[key]["weight_pct"]=float(x.get("weight_pct") or 0)
        else:
            result[key]["weight_pct"]+=float(x.get("weight_pct") or 0)
    return result

def yahoo_map():
    current=json.loads(CURRENT_PARENT.read_text(encoding="utf-8"))
    by_isin={}
    by_ticker={}
    by_ticker_exchange={}
    by_name={}
    for x in current.get("holdings",[]):
        if x.get("yahoo_symbol"):
            isin=str(x.get("isin") or "").upper()
            ticker=normalized_name(x.get("ticker"))
            exchange=normalized_name(x.get("exchange"))
            if isin: by_isin[isin]=x["yahoo_symbol"]
            if ticker:
                if ticker not in by_ticker: by_ticker[ticker]=x["yahoo_symbol"]
                elif by_ticker[ticker]!=x["yahoo_symbol"]: by_ticker[ticker]=None
            if ticker and exchange: by_ticker_exchange[ticker+"|"+exchange]=x["yahoo_symbol"]
            name_key=normalized_name(x.get("name"))
            if name_key:
                if name_key not in by_name: by_name[name_key]=x["yahoo_symbol"]
                elif by_name[name_key]!=x["yahoo_symbol"]: by_name[name_key]=None
    return by_isin,by_ticker,by_ticker_exchange,by_name

def yahoo_symbol_for_listing(row):
    """Resolve the actual traded line from BlackRock Exchange, not issuer ISIN domicile."""
    isin=str(row.get("isin") or "").strip().upper()
    if isin in YAHOO_OVERRIDES:
        return YAHOO_OVERRIDES[isin]
    ticker=str(row.get("ticker") or "").strip()
    if not ticker:
        return None
    symbol=ticker.replace(" ","-")
    if symbol.endswith("."): symbol=symbol[:-1]
    ex=normalized_name(row.get("exchange"))
    # US-listed lines must not inherit .IR merely because the issuer is Irish-domiciled.
    if ex.startswith("NASDAQ") or ex in ("NYSE","NEWYORKSTOCKEXCHANGE","NEWYORKSTOCKEXCHANGEINC","NYSEARCA","NYSEAMERICAN"):
        return symbol
    suffixes=[
        (("TOKYOSTOCKEXCHANGE","TOKYO"),".T"),
        (("HONGKONG","HONGKONGEXCHANGES"),".HK"),
        (("AUSTRALIANSECURITIESEXCHANGE","ASX"),".AX"),
        (("LONDONSTOCKEXCHANGE","LONDON"),".L"),
        (("EURONEXTPARIS","PARIS"),".PA"),
        (("BORSAITALIANA","MILAN"),".MI"),
        (("EURONEXTBRUSSELS","BRUSSELS"),".BR"),
        (("EURONEXTAMSTERDAM","AMSTERDAM"),".AS"),
        (("SIXSWISSEXCHANGE","SWISS"),".SW"),
        (("TORONTOSTOCKEXCHANGE","TSX","CANADIANSECURITIES"),".TO"),
        (("SINGAPOREEXCHANGE","SINGAPORE"),".SI"),
        (("BOLSADEMADRID","MADRID"),".MC"),
        (("NASDAQOMXHELSINKI","HELSINKI"),".HE"),
        (("NASDAQOMXSTOCKHOLM","STOCKHOLM"),".ST"),
        (("OSLOBORS","OSLO"),".OL"),
        (("COPENHAGEN","NASDAQOMXCOPENHAGEN"),".CO"),
        (("TELAVIV","TELAVIVSTOCKEXCHANGE"),".TA"),
        (("NEWZEALANDX","NEWZEALANDSTOCKEXCHANGE"),".NZ"),
        (("EURONEXTLISBON","LISBON"),".LS"),
    ]
    for needles,suffix in suffixes:
        if any(n in ex for n in needles):
            if suffix==".HK" and symbol.isdigit():
                symbol=symbol.zfill(4)
            return symbol+suffix
    # Fallback to the legacy ISIN resolver only when the exchange is not recognized.
    return yahoo_ticker(ticker,isin)

def prices_asof(rows, as_of, rate_data, use_6m_only=False):
    by_isin,by_ticker,by_ticker_exchange,by_name=yahoo_map()
    symbol_rows={}
    unmapped=[]
    for row in rows:
        ticker=normalized_name(row["ticker"])
        isin=str(row.get("isin") or "").upper()
        exchange_key=ticker+"|"+normalized_name(row.get("exchange"))
        sym=yahoo_symbol_for_listing(row) or by_isin.get(isin) or by_ticker_exchange.get(exchange_key) or by_ticker.get(ticker) or by_name.get(normalized_name(row["name"]))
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
                if isinstance(close,pd.DataFrame): close=close.iloc[:,0]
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
                          "volatility_3y_pct":vol*100,"momentum_price_date":str(close.index[-22].date())}
            except Exception:
                continue
        print("Historical Yahoo coverage",as_of,pos+len(chunk),"/",len(syms),"valid",len(raw))
    valid_rows=[]
    for row in rows:
        base=raw.get(row.get("yahoo_symbol"))
        if not base: continue
        rf=risk_free_for_location(row.get("location"),rate_data,as_of)
        r6=float(base["momentum_6m_pct"])/100.0
        r12=float(base["momentum_12m_pct"])/100.0
        vol=float(base["volatility_3y_pct"])/100.0
        adj6=(r6-float(rf["rf_6m"]))/vol
        adj12=(r12-float(rf["rf_12m"]))/vol
        row.update(base)
        row.update({"risk_free_6m_pct":float(rf["rf_6m"])*100,
                    "risk_free_12m_pct":float(rf["rf_12m"])*100,
                    "risk_free_country":rf.get("country"),
                    "risk_free_series_id":rf.get("series_id"),
                    "risk_free_source_type":rf.get("source_type"),
                    "risk_free_status":rf.get("status"),
                    "risk_free_avg_6m_annual_pct":rf.get("avg_rate_6m_annual_pct"),
                    "risk_free_avg_12m_annual_pct":rf.get("avg_rate_12m_annual_pct"),
                    "price_momentum_6m_excess_pct":(r6-float(rf["rf_6m"]))*100,
                    "price_momentum_12m_excess_pct":(r12-float(rf["rf_12m"]))*100,
                    "risk_adjusted_6m":adj6,"risk_adjusted_12m":adj12})
        valid_rows.append(row)
    def zscore(field):
        vals=np.array([float(x[field]) for x in valid_rows if x.get(field) is not None and np.isfinite(x[field])],dtype=float)
        if len(vals)<2: return
        mean=float(vals.mean());sd=float(vals.std(ddof=0))
        for row in valid_rows:
            value=row.get(field)
            row["z_"+field]=(float(value)-mean)/sd if value is not None and sd else 0.0
    zscore("risk_adjusted_6m")
    zscore("risk_adjusted_12m")
    combined_rows=[x for x in valid_rows if x.get("z_risk_adjusted_6m") is not None and x.get("z_risk_adjusted_12m") is not None]
    combined=[x["z_risk_adjusted_6m"] if use_6m_only else 0.5*x["z_risk_adjusted_6m"]+0.5*x["z_risk_adjusted_12m"] for x in combined_rows]
    if combined:
        arr=np.array(combined,dtype=float);mu=float(arr.mean());sd=float(arr.std(ddof=0))
        for row,value in zip(combined_rows,combined):
            z=(value-mu)/sd if sd else 0.0
            zcap=max(-3.0,min(3.0,z))
            score=1+zcap if zcap>0 else 1/(1-zcap)
            row.update(momentum_combined_raw=value,momentum_z=z,
                       momentum_z_winsorized=zcap,momentum_score_proxy=score)
    return raw, {"symbols":len(syms),"valid":len(valid_rows),"unmapped":unmapped[:100],
                 "valid_parent_rows":len(valid_rows)}

def scenario_metrics(selected, actual_by_id, actual_alias_index, field):
    matched=[(x,resolve_key(x,actual_alias_index)) for x in selected]
    matched=[(x,k) for x,k in matched if k in actual_by_id]
    actual_top=sorted(actual_by_id.items(),key=lambda kv:float(kv[1].get("weight_pct") or 0),reverse=True)[:10]
    model_top=sorted(selected,key=lambda x:float(x.get(field) or 0),reverse=True)[:10]
    actual_top_ids={k for k,_ in actual_top}
    model_top_ids={resolve_key(x,actual_alias_index) for x in model_top}
    pairs=[(float(x.get(field) or 0),float(actual_by_id[k].get("weight_pct") or 0))
           for x,k in matched]
    if len(pairs)>=2:
        corr=float(np.corrcoef([x[0] for x in pairs],[x[1] for x in pairs])[0,1])
        mae=float(np.mean([abs(x[0]-x[1]) for x in pairs]))
        rmse=float(np.sqrt(np.mean([(x[0]-x[1])**2 for x in pairs])))
    else: corr=mae=rmse=None
    captured=sum(float(actual_by_id[k].get("weight_pct") or 0) for _,k in matched)
    return {"selected_count":len(selected),"matched_count":len(matched),
      "precision_pct":len(matched)/len(selected)*100 if selected else None,
      "recall_pct":len(matched)/len(actual_by_id)*100 if actual_by_id else None,
      "actual_weight_captured_pct":captured,"weight_correlation_on_matches":corr,
      "weight_mae_pp":mae,"weight_rmse_pp":rmse,"top10_overlap":len(actual_top_ids & model_top_ids),
      "model_top10":[{"ticker":x["ticker"],"isin":x.get("isin"),"name":x["name"],"rank":x["proxy_rank"],
        "weight_pct":x.get(field),"actual_iwmo_weight_pct":x.get("actual_iwmo_weight_pct")} for x in model_top]}

def clean_json(value):
    if isinstance(value, dict):
        return {str(k):clean_json(v) for k,v in value.items()}
    if isinstance(value, list):
        return [clean_json(v) for v in value]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, (int, np.integer)):
        return int(value)
    return value

def main():
    if not IWMO_SNAPSHOT.exists() or not PREVIOUS_SNAPSHOT.exists():
        raise FileNotFoundError("Required IWMO current/previous snapshots missing")
    actual_doc=json.loads(IWMO_SNAPSHOT.read_text(encoding="utf-8"))
    previous_doc=json.loads(PREVIOUS_SNAPSHOT.read_text(encoding="utf-8"))
    actual_eq=[x for x in actual_doc.get("holdings",[]) if str(x.get("Asset Class") or "").lower()=="equity"]
    previous_eq=[x for x in previous_doc.get("holdings",[]) if str(x.get("Asset Class") or "").lower()=="equity"]
    # Enrich September IWMO historical holdings with verified ISINs from the current Parent
    # universe and June BlackRock snapshot, matching on ticker + normalized company name.
    isin_by_tn={}
    for item in json.loads(CURRENT_PARENT.read_text(encoding="utf-8")).get("holdings",[]):
        if item.get("isin"):
            isin_by_tn[normalized_name(item.get("ticker"))+"|"+normalized_name(item.get("name"))]=str(item.get("isin")).strip().upper()
    for item in previous_eq:
        if not item.get("isin"):
            item["isin"]=isin_by_tn.get(normalized_name(item.get("ticker"))+"|"+normalized_name(item.get("name")),"")
        if item.get("isin"):
            isin_by_tn[normalized_name(item.get("ticker"))+"|"+normalized_name(item.get("name"))]=str(item.get("isin")).strip().upper()
    for item in actual_eq:
        if not item.get("isin"):
            item["isin"]=isin_by_tn.get(normalized_name(item.get("ticker"))+"|"+normalized_name(item.get("name")),"")
    actual_by_id=holdings_by_security(actual_eq)
    previous_by_id=holdings_by_security(previous_eq)
    actual_alias_index=build_alias_index(actual_eq)
    previous_alias_index=build_alias_index(previous_eq)
    rows,source_url,source_meta=get_historical_swda(AS_OF)
    parent_archive={"downloaded_at":datetime.now(timezone.utc).isoformat(),"source_status":"official_blackrock_historical",
      "source_url":source_url,"as_of_date":AS_OF,"holdings":rows}
    Path("holdings/parent_snapshots/20261130.json").write_text(json.dumps(clean_json(parent_archive),ensure_ascii=False,indent=2),encoding="utf-8")
    rates,rate_series_meta=load_local_rate_series("2025-10-01","2026-10-31")
    trigger_path=Path("holdings/conditional_rebalance_2026.json")
    trigger_doc=json.loads(trigger_path.read_text(encoding="utf-8")) if trigger_path.exists() else None
    use_6m_only=bool(trigger_doc and trigger_doc.get("november_2026",{}).get("trigger_proxy"))
    mom,coverage=prices_asof(rows,AS_OF,rates,use_6m_only=use_6m_only)
    ranked=sorted([x for x in rows if x.get("momentum_z") is not None and x["momentum_z"]>0],
                  key=lambda x:x["momentum_z"],reverse=True)
    for i,x in enumerate(ranked,1): x["proxy_rank"]=i
    target=347
    pure=ranked[:target]
    priority_count=int(math.ceil(target*0.5))
    buffer_upper=int(math.ceil(target*1.5))
    priority=ranked[:priority_count]
    priority_ids={security_key(x) for x in priority}
    retained=[x for x in ranked if resolve_key(x,previous_alias_index) is not None
              and priority_count < x["proxy_rank"] <= buffer_upper
              and security_key(x) not in priority_ids]
    buffered=list(priority)
    for x in retained:
        if len(buffered)>=target: break
        buffered.append(x)
    buffered_ids={security_key(x) for x in buffered}
    for x in ranked:
        if len(buffered)>=target: break
        if security_key(x) not in buffered_ids:
            buffered.append(x);buffered_ids.add(security_key(x))
    def cap_issuer_weights(items, weights, cap=5.0):
        """Apply a 5% cap by issuer and redistribute excess pro-rata."""
        def issuer_key(item):
            name=str(item.get("name") or item.get("Name") or item.get("ticker") or "").upper()
            name=re.sub(r"\bCLASS\s+[A-Z0-9]+\b"," ",name)
            name=re.sub(r"\bSERIES\s+[A-Z0-9]+\b"," ",name)
            name=re.sub(r"\b(ORDINARY SHARES|ORDINARY|SPONSORED ADR|ADR|ADS)\b"," ",name)
            return re.sub(r"\s+"," ",re.sub(r"[^A-Z0-9]+"," ",name)).strip()
        groups={}
        for item in items:
            key=issuer_key(item)
            groups.setdefault(key,[]).append((item,max(0.0,float(weights.get(security_key(item),0.0)))))
        totals={key:sum(value for _,value in members) for key,members in groups.items()}
        allocated,active,remaining={},set(totals),100.0
        while active:
            denom=sum(totals[key] for key in active)
            if denom<=0: break
            scale=remaining/denom
            over=[key for key in active if totals[key]*scale>cap+1e-10]
            if not over:
                for key in active: allocated[key]=totals[key]*scale
                break
            for key in over:
                allocated[key]=cap
                remaining-=cap
                active.remove(key)
        out={}
        for key,members in groups.items():
            total=totals[key]
            issuer_weight=allocated.get(key,0.0)
            for item,value in members:
                out[security_key(item)]=issuer_weight*value/total if total else 0.0
        return out

    def assign_proforma(selected, field):
        raw=[max(0,float(x["parent_weight_pct"]))*max(0,float(x.get("momentum_score_proxy") or 0)) for x in selected]
        denom=sum(raw)
        base={security_key(x):(w/denom*100 if denom else 0.0) for x,w in zip(selected,raw)}
        capped=cap_issuer_weights(selected,base)
        for x in selected: x[field]=capped.get(security_key(x),0.0)
    assign_proforma(pure,"pure_proforma_weight_pct")
    assign_proforma(buffered,"buffer_proforma_weight_pct")
    previous_total=sum(float(x.get("weight_pct") or 0) for x in previous_by_id.values())
    previous_weights={key:(float(x.get("weight_pct") or 0)/previous_total*100 if previous_total else 0.0)
                      for key,x in previous_by_id.items()}
    effective_raw={}
    for x in buffered:
        previous_key=resolve_key(x,previous_alias_index)
        old_weight=previous_weights.get(previous_key,0.0) if previous_key else 0.0
        proforma=float(x.get("buffer_proforma_weight_pct") or 0)
        effective_raw[security_key(x)]=old_weight+(proforma-old_weight)*0.5
    effective_total=sum(effective_raw.values())
    normalized_effective={key:(value/effective_total*100 if effective_total else 0.0)
                          for key,value in effective_raw.items()}
    capped_effective=cap_issuer_weights(buffered,normalized_effective)
    for x in buffered:
        x["buffer_partial50_weight_pct"]=capped_effective.get(security_key(x),0.0)
    pure_ids={security_key(x) for x in pure}
    for x in rows:
        key=security_key(x)
        a=actual_by_id.get(resolve_key(x,actual_alias_index));p=previous_by_id.get(resolve_key(x,previous_alias_index))
        x["security_id"]=key
        x["actual_iwmo_weight_pct"]=float(a.get("weight_pct")) if a else None
        x["previous_iwmo_weight_pct"]=float(p.get("weight_pct")) if p else None
        x["in_actual_iwmo"]=a is not None
        x["in_previous_iwmo"]=p is not None
        x["selected_pure"]=key in pure_ids
        x["selected_buffer"]=key in buffered_ids
        x["pure_proforma_weight_pct"]=next((v["pure_proforma_weight_pct"] for v in pure if security_key(v)==key),None)
        x["buffer_proforma_weight_pct"]=next((v["buffer_proforma_weight_pct"] for v in buffered if security_key(v)==key),None)
        x["buffer_partial50_weight_pct"]=next((v["buffer_partial50_weight_pct"] for v in buffered if security_key(v)==key),None)
    for sel in (pure,buffered):
        for x in sel:
            a=actual_by_id.get(resolve_key(x,actual_alias_index))
            x["actual_iwmo_weight_pct"]=float(a.get("weight_pct")) if a else None
    pure_metrics=scenario_metrics(pure,actual_by_id,actual_alias_index,"pure_proforma_weight_pct")
    buffer_metrics=scenario_metrics(buffered,actual_by_id,actual_alias_index,"buffer_proforma_weight_pct")
    partial_metrics=scenario_metrics(buffered,actual_by_id,actual_alias_index,"buffer_partial50_weight_pct")
    previous_in_parent={resolve_key(x,previous_alias_index) for x in rows}
    previous_in_parent.discard(None)
    prev_in_buffer_keys={resolve_key(x,previous_alias_index) for x in buffered}
    prev_in_buffer_keys.discard(None)
    prev_selected_pure_keys={resolve_key(x,previous_alias_index) for x in pure}
    prev_selected_pure_keys.discard(None)
    prev_in_buffer=len(prev_in_buffer_keys)
    prev_selected_pure=len(prev_selected_pure_keys)
    previous_deletions=len(previous_in_parent-prev_in_buffer_keys)
    valid_rate_rows=[x for x in rows if x.get("risk_free_status") is not None]
    rate_total=sum(float(x.get("parent_weight_pct") or 0) for x in valid_rate_rows)
    rate_ok=sum(float(x.get("parent_weight_pct") or 0) for x in valid_rate_rows if x.get("risk_free_status")=="ok")
    rate_partial=sum(float(x.get("parent_weight_pct") or 0) for x in valid_rate_rows if x.get("risk_free_status")=="partial")
    rate_missing=max(0.0,rate_total-rate_ok-rate_partial)
    rate_country={}
    for x in valid_rate_rows:
        key=x.get("risk_free_country") or "No rate mapping"
        entry=rate_country.setdefault(key,{"count":0,"parent_weight_pct":0.0,"status":x.get("risk_free_status"),"series_id":x.get("risk_free_series_id"),"source_type":x.get("risk_free_source_type")})
        entry["count"]+=1;entry["parent_weight_pct"]+=float(x.get("parent_weight_pct") or 0)
    risk_free_coverage={"eligible_parent_weight_pct":rate_total,"covered_ok_weight_pct":rate_ok,
      "covered_partial_weight_pct":rate_partial,"missing_weight_pct":rate_missing,
      "covered_pct_of_eligible_weight":(rate_ok+rate_partial)/rate_total*100 if rate_total else 0,
      "countries":rate_country,"series_metadata":rate_series_meta}
    metrics={"as_of_date":AS_OF,"actual_holdings_as_of_date":actual_doc.get("as_of_date"),"actual_holdings_downloaded_at":actual_doc.get("downloaded_at"),
      "previous_holdings_date":"2026-09-30","parent_equities":len(rows),"momentum_valid":coverage["valid"],
      "positive_momentum_count":len(ranked),"target_constituents":target,"target_constituents_source":"347 constituents in the official MSCI World Momentum factsheet as of 2026-11-30","actual_iwmo_equities":len(actual_by_id),
      "actual_iwmo_equity_rows":len(actual_eq),"previous_iwmo_equities":len(previous_by_id),"previous_iwmo_matched_parent_equities":len(previous_in_parent),"previous_iwmo_unmatched_parent_equities":len(previous_by_id)-len(previous_in_parent),
      "previous_iwmo_equity_rows":len(previous_eq),"priority_band_count":priority_count,
      "buffer_rank_upper":buffer_upper,"previous_constituents_retained_in_buffer":prev_in_buffer,
      "previous_constituents_selected_pure":prev_selected_pure,"previous_constituents_deleted_by_buffer":previous_deletions,
      "risk_free_covered_weight_pct":rate_ok+rate_partial,"risk_free_missing_weight_pct":rate_missing,
      "pure_selection":pure_metrics,"rank_buffer_selection":buffer_metrics,
      "rank_buffer_plus_partial_turnover_50":partial_metrics}
    output={"generated_at":datetime.now(timezone.utc).isoformat(),"as_of_date":AS_OF,
      "price_basis":"unadjusted_local_close_auto_adjust_false",
      "source_url":source_url,"source_metadata":source_meta,"price_coverage":coverage,
      "risk_free_rate_coverage":risk_free_coverage,"conditional_rebalance_diagnostic":trigger_doc,
      "momentum_horizon":"6m_only" if use_6m_only else "50_50_6m_12m",
      "method":"MSCI July 2025 structure: unadjusted local close-price returns excluding latest month, local risk-free return subtraction (6m/12m averages of annualized short-term rates converted to cumulative horizon returns), 3y weekly volatility ending T-1 month, z-score combination and score transformation; select top N by positive un-winsorized Momentum Z; rank buffer: top 50% prioritized, previous constituents within ranks 50%-150% of N retained, then fill by rank; weight = Parent market-cap proxy x Momentum Score; apply 5% issuer cap with pro-rata redistribution; partial turnover: effective weight = previous weight + (pro-forma - previous weight)/2 for retained/additional securities; deletions are not buffered; normalize and reapply issuer cap.",
      "limitations":["Historical SWDA holdings and market values are a proxy, not official MSCI World Parent constituents/float-adjusted weights",
       "Security matching uses ISIN, ticker+exchange, and only unambiguous ticker/name aliases; historical ISINs are enriched from the current Parent universe and September snapshot where ticker+name match exactly",
       "Yahoo symbol mapping uses ISIN, ticker+exchange, unambiguous ticker, then exact normalized name; ambiguous tickers are not blindly assigned a generic Yahoo symbol",
       "Risk-free series are exact for the US, UK, Canada and Eurozone; Japan, Switzerland, Australia and smaller markets use short-term-rate proxies or may have incomplete coverage. The average annualized rate is converted to cumulative 6m/12m returns as an approximation",
       "The previous holdings used by the buffer proxy are IWMO ETF holdings from 2026-09-30, not official MSCI index constituents/weights; representative sampling can differ",
       "The target count of 347 is from the official MSCI World Momentum factsheet as of 2026-11-30; the ETF snapshot is not the index constituent list",
       "5% issuer cap is implemented as a working assumption based on the SEC product filing; issuer grouping is inferred from normalized company names and requires validation",
       "Yahoo Finance unadjusted Close prices may be missing or mismapped for some historical securities",
       "Conditional-rebalance trigger uses URTH as a proxy for MSCI World; November 2026 shows no trigger, but the official index series is not available in this model"],
      "metrics":metrics,"holdings":rows}
    OUT_JSON.write_text(json.dumps(clean_json(output),ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    fields=list(dict.fromkeys(k for x in rows for k in x))
    with OUT_CSV.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    print("November 2026 review reconstruction:",json.dumps(clean_json(metrics),ensure_ascii=False,allow_nan=False))
    print("Saved",OUT_JSON,"and",OUT_CSV)

if __name__=="__main__":
    main()
