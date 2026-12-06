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
            data = yf.download(chunk, period="5y", interval="1d", auto_adjust=False,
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
                vol_close = close.iloc[:-21]  # end the 3y volatility window at T-1 month, like price momentum
                weekly = vol_close.resample("W-FRI").last().dropna().pct_change().dropna()
                if len(weekly) < 156:
                    continue
                vol = float(weekly.iloc[-156:].std() * math.sqrt(52))
                if not vol or not np.isfinite(vol):
                    continue
                raw[sym] = {"momentum_6m_pct":round(r6*100,2),"momentum_12m_pct":round(r12*100,2),
                            "volatility_3y_weekly_pct":round(vol*100,2),
                            "risk_adjusted_6m":r6/vol,"risk_adjusted_12m":r12/vol,
                            "momentum_data_date":str(close.index[-22].date()),
                            "latest_quote_date":str(close.index[-1].date())}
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
    selected = ranked[:TARGET_CONSTITUENTS]
    # Buffer diagnostic: treat current IWMO constituents as a proxy for prior index members.
    # This is NOT an exact MSCI buffer reconstruction because prior official index constituents are unavailable.
    buffer_limit = int(math.ceil(TARGET_CONSTITUENTS * 1.5))
    priority = ranked[:int(math.ceil(TARGET_CONSTITUENTS * 0.5))]
    priority_ids = {x.get("isin") for x in priority}
    retained = [x for x in ranked if x.get("actual_iwmo_weight_pct") is not None
                and x["parent_proxy_rank"] > len(priority)
                and x["parent_proxy_rank"] <= buffer_limit
                and x.get("isin") not in priority_ids]
    buffer_selected = list(priority)
    for x in retained:
        if len(buffer_selected) >= TARGET_CONSTITUENTS:
            break
        buffer_selected.append(x)
    buffer_ids = {x.get("isin") for x in buffer_selected}
    for x in ranked:
        if len(buffer_selected) >= TARGET_CONSTITUENTS:
            break
        if x.get("isin") not in buffer_ids:
            buffer_selected.append(x)
            buffer_ids.add(x.get("isin"))

    def capped_issuer_weights(items):
        """Apply a 5% issuer cap and redistribute excess pro-rata across uncapped issuers."""
        if not items:
            return {}
        def issuer_key(item):
            name = str(item.get("name") or item.get("ticker") or "").upper()
            name = re.sub(r"\bCLASS\s+[A-Z0-9]+\b", " ", name)
            name = re.sub(r"\bSERIES\s+[A-Z0-9]+\b", " ", name)
            name = re.sub(r"\b(ORDINARY SHARES|ORDINARY|SPONSORED ADR|ADR|ADS)\b", " ", name)
            name = re.sub(r"[^A-Z0-9]+", " ", name)
            return re.sub(r"\s+", " ", name).strip()
        groups = {}
        for item in items:
            raw = max(0.0, float(item.get("_raw_weight") or 0.0))
            key = issuer_key(item)
            groups.setdefault(key, []).append((item, raw))
        totals = {k:sum(v for _,v in members) for k,members in groups.items()}
        allocated, active, remaining = {}, set(totals), 100.0
        cap = 5.0
        while active:
            denom = sum(totals[k] for k in active)
            if denom <= 0:
                break
            scale = remaining / denom
            over = [k for k in active if totals[k] * scale > cap + 1e-10]
            if not over:
                for k in active:
                    allocated[k] = totals[k] * scale
                break
            for k in over:
                allocated[k] = cap
                remaining -= cap
                active.remove(k)
        out = {}
        for key,members in groups.items():
            total = totals[key]
            issuer_weight = allocated.get(key, 0.0)
            for item,raw in members:
                out[item.get("isin")] = issuer_weight * raw / total if total else 0.0
        return out

    def assign_weights(items, pre_field, cap_field):
        raw = [max(0.0, float(x.get("weight_pct") or 0.0)) *
               max(0.0, float(x.get("momentum_score_proxy") or 0.0)) for x in items]
        denom = sum(raw)
        for x,w in zip(items,raw):
            x["_raw_weight"] = (w/denom*100.0) if denom else 0.0
            x[pre_field] = x["_raw_weight"]
        capped = capped_issuer_weights(items)
        for x in items:
            x[cap_field] = capped.get(x.get("isin"))
            x.pop("_raw_weight",None)

    assign_weights(selected,"model_weight_pre_cap_pct","model_weight_capped_pct")
    assign_weights(buffer_selected,"buffer_model_weight_pre_cap_pct","buffer_model_weight_capped_pct")
    # Independent 40-stock candidate portfolio; research shortlist, not a live recommendation.
    eligible_candidates = [x for x in ranked if x.get("momentum_6m_pct", -1) > 0
                           and x.get("momentum_12m_pct", -1) > 0
                           and x.get("volatility_3y_weekly_pct", 999) <= 60]
    candidate_portfolio = []
    sector_counts = {}
    for x in eligible_candidates:
        sector = x.get("Sector") or "Other"
        if sector_counts.get(sector, 0) >= 6:
            continue
        candidate_portfolio.append(x)
        sector_counts[sector] = sector_counts.get(sector, 0) + 1
        if len(candidate_portfolio) >= 40:
            break
    candidate_isins = {x.get("isin") for x in candidate_portfolio}
    selected_isins = {x.get("isin") for x in selected}
    buffer_isins = {x.get("isin") for x in buffer_selected}
    for x in rows:
        x["selected_proxy"] = x.get("isin") in selected_isins
        x["buffer_selected_proxy"] = x.get("isin") in buffer_isins
        x["candidate_40"] = x.get("isin") in candidate_isins
        x["candidate_equal_weight_pct"] = round(100.0 / len(candidate_portfolio), 4) if x.get("isin") in candidate_isins and candidate_portfolio else None
        x.setdefault("model_weight_pre_cap_pct", None)
        x.setdefault("model_weight_capped_pct", None)
        x.setdefault("buffer_model_weight_pre_cap_pct", None)
        x.setdefault("buffer_model_weight_capped_pct", None)
        x["active_weight_vs_iwmo_pp"] = (x["model_weight_capped_pct"] - x["actual_iwmo_weight_pct"]) if x["model_weight_capped_pct"] is not None and x["actual_iwmo_weight_pct"] is not None else None
        x["buffer_active_weight_vs_iwmo_pp"] = (x["buffer_model_weight_capped_pct"] - x["actual_iwmo_weight_pct"]) if x["buffer_model_weight_capped_pct"] is not None and x["actual_iwmo_weight_pct"] is not None else None
    rows.sort(key=lambda x:(x.get("parent_proxy_rank") or 99999))
    current_date = max((x.get("momentum_data_date") for x in rows if x.get("momentum_data_date")), default=None)
    # Explicit quote-coverage diagnostics: symbol mapping alone is not proof of usable price history.
    dated_rows = [x for x in rows if x.get("momentum_data_date")]
    momentum_date_counts, quote_date_counts = {}, {}
    for item in dated_rows:
        d = item["momentum_data_date"]
        momentum_date_counts[d] = momentum_date_counts.get(d, 0) + 1
        qd = item.get("latest_quote_date")
        if qd:
            quote_date_counts[qd] = quote_date_counts.get(qd, 0) + 1
    latest_quote_date = max(quote_date_counts, default=None)
    quote_coverage = {
      "priced_constituents": len(mom),
      "unpriced_or_insufficient_history": len(rows) - len(mom),
      "coverage_pct_by_constituent_count": round(len(mom) / len(rows) * 100, 2) if rows else 0,
      "coverage_pct_by_parent_weight": round(sum(x.get("weight_pct") or 0 for x in rows if x.get("yahoo_symbol") in mom) / total_weight * 100, 2) if total_weight else 0,
      "latest_quote_date": latest_quote_date,
      "latest_momentum_endpoint": current_date,
      "quote_date_distribution": dict(sorted(quote_date_counts.items())),
      "momentum_endpoint_distribution": dict(sorted(momentum_date_counts.items()))
    }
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
      "quote_coverage":quote_coverage,
      "candidate_portfolio_count":len(candidate_portfolio),
      "candidate_portfolio_sector_counts":sector_counts,
      "candidate_portfolio_method":"Top momentum rank among names with positive 6m and 12m returns, 3y weekly volatility <=60%, maximum six constituents per sector; equal-weight research model, not an official MSCI or BlackRock rule.",
      "candidate_portfolio":[{"ticker":x.get("ticker"),"name":x.get("name"),"isin":x.get("isin"),"sector":x.get("Sector"),"yahoo_symbol":x.get("yahoo_symbol"),"parent_proxy_rank":x.get("parent_proxy_rank"),"momentum_6m_pct":x.get("momentum_6m_pct"),"momentum_12m_pct":x.get("momentum_12m_pct"),"volatility_3y_weekly_pct":x.get("volatility_3y_weekly_pct"),"momentum_score_proxy":x.get("momentum_score_proxy"),"latest_quote_date":x.get("latest_quote_date"),"equal_weight_pct":round(100.0/len(candidate_portfolio),4)} for x in candidate_portfolio],
      "target_constituents":TARGET_CONSTITUENTS,
      "selected_count":len(selected),
      "selected_match_iwmo_count":len([x for x in selected if x.get("in_iwmo")]),
      "selected_match_iwmo_weight_pct":round(sum(x.get("actual_iwmo_weight_pct") or 0 for x in selected if x.get("in_iwmo")),4),
      "selected_model_weight_matched_pct":round(sum(x.get("model_weight_capped_pct") or 0 for x in selected if x.get("in_iwmo")),4),
      "selected_model_weight_sum_pct":round(sum(x.get("model_weight_capped_pct") or 0 for x in selected),4),
      "buffer_selected_count":len(buffer_selected),
      "buffer_selected_match_iwmo_count":len([x for x in buffer_selected if x.get("in_iwmo")]),
      "buffer_selected_match_iwmo_weight_pct":round(sum(x.get("actual_iwmo_weight_pct") or 0 for x in buffer_selected if x.get("in_iwmo")),4),
      "buffer_model_weight_matched_pct":round(sum(x.get("buffer_model_weight_capped_pct") or 0 for x in buffer_selected if x.get("in_iwmo")),4),
      "buffer_model_weight_sum_pct":round(sum(x.get("buffer_model_weight_capped_pct") or 0 for x in buffer_selected),4),
      "parent_match_iwmo_count":len(matched),
      "price_basis":"unadjusted_local_close_auto_adjust_false",
        "method":"6m/12m unadjusted local Close price return excluding latest month; 3y weekly volatility adjustment; cross-sectional z-scores across available SWDA universe; equal 50/50; final standardization and +/-3 winsorization; score transformation; pure top-347 rank selection; weights = SWDA parent proxy weight x Momentum Score, with both uncapped and hypothetical 5% issuer-cap scenarios. Buffer variant: top 50% ranks prioritized, then current IWMO members in the 150% rank buffer, then fill by rank.",
      "limitations":["No local risk-free-rate subtraction","SWDA holdings and weights are a proxy, not the official MSCI World constituent file","5% issuer-cap applicability to MSCI World is not explicitly confirmed by Appendix II, which lists MSCI ACWI Momentum and MSCI USA Momentum as 5% examples","Issuer grouping for the 5% cap uses normalized issuer names and needs validation","Buffer diagnostic uses current IWMO holdings as a proxy for prior MSCI constituents, not the official prior-review list","No 50% partial-turnover implementation because official prior-review index weights are unavailable","Yahoo symbols and adjusted price histories may be incomplete or mismatched","Current cross-section only; no historical parent constituents, so no survivorship-free backtest"],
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
