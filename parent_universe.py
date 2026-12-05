#!/usr/bin/env python3
"""Build a transparent MSCI World Parent proxy and an independent IWMO reconstruction."""
import csv, io, json, math, re, sys
from datetime import datetime, timezone
from pathlib import Path
import requests

from monitor_holdings import API_URL, HEADERS, yahoo_ticker

PRODUCT_ID = "251882"  # iShares Core MSCI World UCITS ETF (SWDA), parent-universe proxy
CSV_URL = ("https://www.ishares.com/uk/professionals/en/products/251882/"
           "ishares-msci-world-ucits-etf-acc-fund/1506575576011.ajax"
           "?dataType=fund&fileName=SWDA_holdings&fileType=csv")
ROOT = Path("holdings")
OUT_JSON = ROOT / "parent_universe.json"
OUT_CSV = ROOT / "parent_universe.csv"
TARGET_CONSTITUENTS = 347  # MSCI World Momentum Index constituents, latest public MSCI factsheet
CHUNK_SIZE = 45

def parse_weight(v):
    try:
        return float(str(v).replace(",", "").replace("%", "").strip())
    except Exception:
        return None

def download_parent():
    params = {"appSubType":"ISHARES","appType":"PRODUCT_PAGE","component":"holdings.all",
              "locale":"en_GB","portfolioId":PRODUCT_ID,"targetSite":"uk-ishares",
              "userType":"individual","excludeContent":"true"}
    errors = []
    try:
        r = requests.get(API_URL, params=params, headers=HEADERS, timeout=60)
        r.raise_for_status()
        j = r.json()
        dp = j.get("componentsByNameMap", {}).get("holdings", {}).get("containersByNameMap", {}).get("all", {}).get("dataPointsByNameMap", {})
        cols = {"Issuer Ticker":"ticker","Name":"issueName","Sector":"sectorName",
                "Asset Class":"assetClass","Market Value":"marketValue","Weight (%)":"holdingPercent",
                "Nominal":"unitsHeld","ISIN":"isin","Market Currency":"currencyCode"}
        n = max((len(dp.get(src, {}).get("value", [])) for src in cols.values()), default=0)
        if n >= 800:
            rows = []
            for i in range(n):
                row = {dst:(dp.get(src,{}).get("value",[])[i] if i < len(dp.get(src,{}).get("value",[])) else "") for dst,src in cols.items()}
                row["ticker"] = str(row.get("Issuer Ticker") or "").strip()
                row["name"] = str(row.get("Name") or "").strip()
                row["isin"] = str(row.get("ISIN") or "").strip()
                row["weight_pct"] = parse_weight(row.get("Weight (%)"))
                rows.append(row)
            equities = [x for x in rows if str(x.get("Asset Class","")).lower() == "equity" and x.get("ticker") and x.get("weight_pct") is not None]
            if len(equities) >= 800:
                return equities, r.url, "official_ishares_swda_api"
        errors.append("iShares product-data API returned fewer than 800 equity rows")
    except Exception as e:
        errors.append("iShares API: " + repr(e))
    try:
        r = requests.get(CSV_URL, headers=HEADERS, timeout=60)
        r.raise_for_status()
        lines = r.text.splitlines()
        idx = next((i for i,line in enumerate(lines) if "Issuer Ticker" in line and "Weight (%)" in line), None)
        if idx is None:
            raise ValueError("CSV header not found")
        rows = list(csv.DictReader(io.StringIO("\n".join(lines[idx:]))))
        out = []
        for row in rows:
            ticker = (row.get("Issuer Ticker") or "").strip()
            asset = (row.get("Asset Class") or "").strip().lower()
            weight = parse_weight(row.get("Weight (%)"))
            if ticker and asset == "equity" and weight is not None:
                row.update(ticker=ticker, name=(row.get("Name") or "").strip(),
                           isin=(row.get("ISIN") or "").strip(), weight_pct=weight)
                out.append(row)
        if len(out) < 800:
            raise ValueError("Only " + str(len(out)) + " equity rows in CSV")
        return out, r.url, "official_ishares_swda_csv"
    except Exception as e:
        errors.append("iShares CSV: " + repr(e))
    raise RuntimeError("Unable to retrieve a complete SWDA parent proxy: " + "; ".join(errors))

def download_prices(rows):
    import numpy as np
    import pandas as pd
    import yfinance as yf
    symbols = {}
    for row in rows:
        sym = yahoo_ticker(row["ticker"], row.get("isin"))
        if sym:
            symbols.setdefault(sym, row)
    raw = {}
    syms = list(symbols)
    for start in range(0, len(syms), CHUNK_SIZE):
        chunk = syms[start:start+CHUNK_SIZE]
        try:
            data = yf.download(chunk, period="5y", interval="1d", auto_adjust=True,
                               group_by="ticker", threads=True, progress=False)
        except Exception as e:
            print("Yahoo batch failed", start, repr(e))
            continue
        if data is None or data.empty:
            continue
        for sym in chunk:
            try:
                if isinstance(data.columns, pd.MultiIndex):
                    if sym in data.columns.get_level_values(0):
                        close = data[sym]["Close"].dropna()
                    elif sym in data.columns.get_level_values(1):
                        close = data.xs(sym, axis=1, level=1)["Close"].dropna()
                    else:
                        continue
                else:
                    close = data["Close"].dropna()
                if len(close) < 274:
                    continue
                endp, p6, p12 = float(close.iloc[-22]), float(close.iloc[-148]), float(close.iloc[-274])
                r6, r12 = endp/p6-1, endp/p12-1
                weekly = close.resample("W-FRI").last().dropna().pct_change().dropna()
                if len(weekly) < 156:
                    continue
                vol = float(weekly.iloc[-156:].std() * math.sqrt(52))
                if not vol or not np.isfinite(vol):
                    continue
                raw[sym] = {"momentum_6m_pct":round(r6*100,2),"momentum_12m_pct":round(r12*100,2),
                            "volatility_3y_weekly_pct":round(vol*100,2),
                            "risk_adjusted_6m":r6/vol,"risk_adjusted_12m":r12/vol,
                            "momentum_data_date":str(close.index[-22].date())}
            except Exception:
                continue
        print("Yahoo coverage batch", min(start+CHUNK_SIZE,len(syms)), "/",len(syms), "valid",len(raw))
    def zmap(field):
        vals = {k:v[field] for k,v in raw.items() if v.get(field) is not None and np.isfinite(v[field])}
        if len(vals) < 2:
            return {}
        mean = float(np.mean(list(vals.values())))
        sd = float(np.std(list(vals.values()), ddof=0))
        return {k:((v-mean)/sd if sd else 0.0) for k,v in vals.items()}
    z6, z12 = zmap("risk_adjusted_6m"), zmap("risk_adjusted_12m")
    combined = {}
    for sym in raw:
        if sym in z6 and sym in z12:
            combined[sym] = .5*z6[sym] + .5*z12[sym]
        elif sym in z6:
            combined[sym] = z6[sym]
    if combined:
        vals = list(combined.values())
        mean, sd = float(np.mean(vals)), float(np.std(vals,ddof=0))
        for sym, value in combined.items():
            z = (value-mean)/sd if sd else 0.0
            zcap = max(-3.0,min(3.0,z))
            score = 1+zcap if zcap > 0 else 1/(1-zcap)
            raw[sym].update(momentum_combined_raw=value, momentum_z=round(z,4),
                            momentum_z_winsorized=round(zcap,4), momentum_score_proxy=round(score,4))
    return raw, symbols

def main():
    ROOT.mkdir(exist_ok=True)
    rows, source_url, source_status = download_parent()
    total_weight = sum(x["weight_pct"] for x in rows)
    if not 95 <= total_weight <= 105:
        raise RuntimeError("SWDA equity weights do not sum to a plausible 100%: " + str(total_weight))
    mom, symbols = download_prices(rows)
    latest = json.loads((ROOT/"latest.json").read_text(encoding="utf-8"))
    actual = {}
    for x in latest.get("holdings",[]):
        if str(x.get("Asset Class","")).lower() == "equity" and x.get("isin"):
            actual[x["isin"]] = x.get("weight_pct")
    for x in rows:
        sym = yahoo_ticker(x["ticker"], x.get("isin"))
        x["yahoo_symbol"] = sym
        x.update(mom.get(sym,{}))
        x["actual_iwmo_weight_pct"] = actual.get(x.get("isin"))
        x["in_iwmo"] = x.get("actual_iwmo_weight_pct") is not None
    ranked = sorted([x for x in rows if x.get("momentum_combined_raw") is not None],
                    key=lambda x:x["momentum_combined_raw"], reverse=True)
    for i,x in enumerate(ranked,1):
        x["parent_proxy_rank"] = i
    selected = [x for x in ranked if x.get("momentum_z",0) > 0][:TARGET_CONSTITUENTS]
    # Provisional theoretical weights: Parent proxy weight x Momentum Score, normalized.
    # No issuer aggregation/cap, buffer or official MSCI risk-free adjustment is applied.
    raw_weights = [max(0,x["weight_pct"]) * x["momentum_score_proxy"] for x in selected]
    denom = sum(raw_weights)
    for x,w in zip(selected,raw_weights):
        x["selected_proxy"] = True
        x["model_weight_pre_cap_pct"] = (w/denom*100) if denom else None
    selected_isins = {x.get("isin") for x in selected}
    for x in rows:
        x["selected_proxy"] = x.get("isin") in selected_isins
        x.setdefault("model_weight_pre_cap_pct", None)
        x["active_weight_vs_iwmo_pp"] = (x["model_weight_pre_cap_pct"] - x["actual_iwmo_weight_pct"]) if x["model_weight_pre_cap_pct"] is not None and x["actual_iwmo_weight_pct"] is not None else None
    rows.sort(key=lambda x:(x.get("parent_proxy_rank") or 99999))
    current_date = max((x.get("momentum_data_date") for x in rows if x.get("momentum_data_date")), default=None)
    matched = [x for x in rows if x.get("in_iwmo")]
    selected_matched = [x for x in selected if x.get("in_iwmo")]
    result = {
      "generated_at":datetime.now(timezone.utc).isoformat(),
      "source_status":source_status,
      "source_url":source_url,
      "parent_proxy_fund":"iShares Core MSCI World UCITS ETF (SWDA), ISIN IE00B4L5Y983",
      "parent_proxy_note":"SWDA holdings are a practical investable proxy for MSCI World, not the official MSCI constituent file or exact float-adjusted index weights. SWDA is physically optimized and may differ from the index.",
      "parent_equity_count":len(rows),
      "parent_weight_sum_pct":round(total_weight,4),
      "momentum_coverage":len(mom),
      "momentum_data_date":current_date,
      "target_constituents":TARGET_CONSTITUENTS,
      "selected_count":len(selected),
      "selected_match_iwmo_count":len(selected_matched),
      "parent_match_iwmo_count":len(matched),
      "selected_match_iwmo_weight_pct":round(sum(x.get("actual_iwmo_weight_pct") or 0 for x in selected_matched),4),
      "method":"6m/12m local-price return excluding latest month; 3y weekly volatility adjustment; cross-sectional z-scores across available SWDA universe; equal 50/50; final standardization and +/-3 winsorization; score transformation; top positive-score 347; provisional weight = SWDA parent proxy weight x score, normalized.",
      "limitations":["No local risk-free-rate subtraction","SWDA holdings and weights are a proxy, not the official MSCI World constituent file","No MSCI issuer-level aggregation or 5% issuer cap","No MSCI buffer rules or 50% partial-turnover implementation","Yahoo symbols and adjusted price histories may be incomplete or mismatched","Current cross-section only; no historical parent constituents, so no survivorship-free backtest"],
      "holdings":rows
    }
    OUT_JSON.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    fields = sorted({k for x in rows for k in x})
    with OUT_CSV.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
    print("Parent proxy:",len(rows),"equities; momentum",len(mom),"; selected",len(selected),
          "; current IWMO matched",len(matched),"; selected matches",len(selected_matched))
if __name__ == "__main__":
    main()
