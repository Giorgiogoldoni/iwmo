#!/usr/bin/env python3
"""Build a separate, explicitly non-official IWMO candidate radar from AZIONARIO."""
import csv
import io
import json
import math
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import quote

import requests

AZ_URL = "https://raw.githubusercontent.com/Giorgiogoldoni/azionario/main/azionario.json"
CHART_BASE = "https://raw.githubusercontent.com/Giorgiogoldoni/azionario/main/data/charts/"
OUT = Path("holdings")
HEADERS = {"User-Agent": "IWMO-AZIONARIO-Candidate-Audit/1.0"}
REGIONS = {"EU", "IT", "US"}


def norm_name(value):
    s = re.sub(r"[^A-Z0-9]", "", (value or "").upper())
    for suffix in ("INCORPORATED", "CORPORATION", "COMPANY", "LIMITED", "PLC", "AG", "SA", "NV", "SE", "SPA", "SAS", "AB", "ASA"):
        if s.endswith(suffix) and len(s) > len(suffix) + 3:
            s = s[:-len(suffix)]
    return s


def ticker_full(value):
    return re.sub(r"[^A-Z0-9]", "", (value or "").upper())


def ticker_key(value):
    return re.sub(r"[^A-Z0-9]", "", (value or "").upper().split(".")[0])


def get_json(url, timeout=30):
    last = None
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            last = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"GET failed: {url}: {last}")


def load_chart(ticker):
    path = ticker.replace(".", "_")
    url = CHART_BASE + quote(path, safe="_-") + ".json"
    try:
        j = get_json(url, timeout=25)
        dates, closes = j.get("date", []), j.get("close", [])
        pairs = [(d, float(c)) for d, c in zip(dates, closes) if c not in (None, "", 0)]
        pairs.sort(key=lambda x: x[0])
        if len(pairs) < 275:
            return ticker, None, "history_under_275_sessions"
        return ticker, pairs, None
    except Exception as exc:
        return ticker, None, str(exc)[:180]


def mean_std(values):
    if not values:
        return 0.0, 0.0
    m = sum(values) / len(values)
    v = sum((x - m) ** 2 for x in values) / len(values)
    return m, math.sqrt(v)


def metrics(pairs):
    # Approximate month-end offsets in trading sessions; latest month is excluded.
    closes = [p[1] for p in pairs]
    end = closes[-22]
    p6, p12 = closes[-148], closes[-274]
    r6, r12 = end / p6 - 1, end / p12 - 1
    # Weekly Friday closes; available history is about 1.5 years, not MSCI's 3 years.
    # Use every fifth trading close as a transparent weekly approximation.
    wk = [closes[i] for i in range(max(0, len(closes) - 262), len(closes), 5)]
    rets = [wk[i] / wk[i - 1] - 1 for i in range(1, len(wk)) if wk[i - 1] > 0]
    vol = (mean_std(rets)[1] * math.sqrt(52)) if len(rets) >= 40 else None
    if not vol or vol <= 0:
        return None
    return {
        "return_6m_ex_last_month_pct": round(r6 * 100, 2),
        "return_12m_ex_last_month_pct": round(r12 * 100, 2),
        "volatility_approx_1y_pct": round(vol * 100, 2),
        "risk_adjusted_6m": r6 / vol,
        "risk_adjusted_12m": r12 / vol,
        "price_asof": pairs[-1][0],
        "history_sessions": len(pairs),
    }


def zscore(values):
    m, sd = mean_std(list(values.values()))
    if sd == 0:
        return {k: 0.0 for k in values}
    return {k: (v - m) / sd for k, v in values.items()}


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    az = get_json(AZ_URL)
    generated = az.get("generato")
    stocks = [x for x in az.get("titoli", []) if x.get("regione") in REGIONS and x.get("ticker")]
    # Preserve the latest record per ticker; do not include ETF / leveraged / thematic tabs.
    by_ticker = {}
    for row in stocks:
        by_ticker[row["ticker"]] = row
    stocks = list(by_ticker.values())

    latest_path = OUT / "latest.json"
    if not latest_path.exists():
        raise RuntimeError("holdings/latest.json missing; cannot compare against IWMO.")
    iwmo = json.loads(latest_path.read_text(encoding="utf-8"))
    if iwmo.get("source_status") != "official_blackrock":
        raise RuntimeError("Latest IWMO holdings are not verified as official BlackRock; candidate comparison stopped.")
    all_holdings = iwmo.get("holdings", [])
    holdings = [h for h in all_holdings if (h.get("Asset Class") or "Equity").strip().lower() == "equity"]
    held_names = [(norm_name(h.get("name") or h.get("Name")), ticker_key(h.get("ticker") or h.get("Issuer Ticker"))) for h in holdings]

    def match(row):
        nm = norm_name(row.get("nome"))
        tf = ticker_full(row.get("ticker"))
        tk = ticker_key(row.get("ticker"))
        for holding in holdings:
            hn = norm_name(holding.get("name") or holding.get("Name"))
            htf = ticker_full(holding.get("ticker") or holding.get("Issuer Ticker"))
            if tf and htf and tf == htf:
                return "ticker_exact", holding
            if nm and hn and nm == hn:
                return "name_exact", holding
        # Ticker-base matches are accepted only with a strong name similarity.
        best = (0.0, None)
        for holding in holdings:
            hn = norm_name(holding.get("name") or holding.get("Name"))
            ht = ticker_key(holding.get("ticker") or holding.get("Issuer Ticker"))
            if tk and ht and tk == ht:
                score = SequenceMatcher(None, nm, hn).ratio()
                if score > best[0]:
                    best = (score, holding)
        if best[0] >= 0.82:
            return "ticker_base_and_name", best[1]
        return None, None

    matched = {}
    for row in stocks:
        method, holding = match(row)
        if method:
            matched[row["ticker"]] = {"method": method, "holding": holding}

    print(f"AZIONARIO equities: {len(stocks)}; IWMO equity holdings: {len(holdings)} of {len(all_holdings)} line items; matched: {len(matched)}")
    results = {}
    errors = {}
    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = {pool.submit(load_chart, row["ticker"]): row["ticker"] for row in stocks}
        for fut in as_completed(futures):
            ticker, pairs, err = fut.result()
            if err:
                errors[ticker] = err
            else:
                m = metrics(pairs)
                if m:
                    results[ticker] = m

    row_by_ticker = {row["ticker"]: row for row in stocks}
    # Keep the large/mid-cap index-like EU+US universe separate from the broader Italy watchlist.
    for group_regions, group_name in (({"EU", "US"}, "core_eu_us"), ({"IT"}, "italy_extended")):
        members = [t for t in results if row_by_ticker[t].get("regione") in group_regions]
        z6 = zscore({t: results[t]["risk_adjusted_6m"] for t in members})
        z12 = zscore({t: results[t]["risk_adjusted_12m"] for t in members})
        combined = {t: 0.5 * z6[t] + 0.5 * z12[t] for t in members}
        zfinal = zscore(combined)
        for ticker in members:
            z = max(-3.0, min(3.0, zfinal[ticker]))
            results[ticker]["z_momentum_proxy"] = round(z, 4)
            results[ticker]["momentum_score_proxy"] = round(1 + z if z > 0 else 1 / (1 - z), 4)
            results[ticker]["ranking_universe"] = group_name

    output = []
    for row in stocks:
        t = row["ticker"]
        m = results.get(t)
        output.append({
            "ticker": t, "name": row.get("nome"), "region": row.get("regione"),
            "country": row.get("paese"), "sector": row.get("settore"),
            "azionario_signal": row.get("segnale"), "azionario_score": row.get("score"),
            "perf_1m_pct": row.get("perf_1m"), "perf_3m_pct": row.get("perf_3m"),
            "perf_6m_pct": row.get("perf_6m"), "iwmo_match": bool(matched.get(t)),
            "match_method": matched.get(t, {}).get("method"),
            "iwmo_weight_pct": (matched.get(t, {}).get("holding") or {}).get("weight_pct"),
            "iwmo_match_name": (matched.get(t, {}).get("holding") or {}).get("name") or (matched.get(t, {}).get("holding") or {}).get("Name"),
            "momentum": m,
            "data_error": errors.get(t),
        })
    # Assign a complete within-universe rank to every scored security, including current IWMO holdings.
    for group_regions, group_name in (({"EU", "US"}, "core_eu_us"), ({"IT"}, "italy_extended")):
        members = [x for x in output if x["region"] in group_regions and x["momentum"]]
        members.sort(key=lambda x: x["momentum"]["momentum_score_proxy"], reverse=True)
        for rank, item in enumerate(members, 1):
            item["momentum_rank_in_universe"] = rank
            item["momentum_universe_size"] = len(members)
            item["momentum_ranking_universe"] = group_name

    core_eligible = [x for x in output if x["region"] in {"EU", "US"} and x["momentum"] and not x["iwmo_match"]]
    italy_eligible = [x for x in output if x["region"] == "IT" and x["momentum"] and not x["iwmo_match"]]
    core_eligible.sort(key=lambda x: x["momentum"]["momentum_score_proxy"], reverse=True)
    italy_eligible.sort(key=lambda x: x["momentum"]["momentum_score_proxy"], reverse=True)
    eligible = core_eligible + italy_eligible
    held = [x for x in output if x["momentum"] and x["iwmo_match"]]
    for i, row in enumerate(core_eligible, 1):
        row["candidate_rank"] = i
        row["candidate_universe"] = "EU+US core"
    for i, row in enumerate(italy_eligible, 1):
        row["candidate_rank"] = i
        row["candidate_universe"] = "Italy extended"
    for row in held:
        row["candidate_rank"] = None


    def average_ranks(values):
        order = sorted(range(len(values)), key=lambda i: values[i])
        ranks = [0.0] * len(values)
        i = 0
        while i < len(order):
            j = i + 1
            while j < len(order) and values[order[j]] == values[order[i]]:
                j += 1
            rank = (i + j - 1) / 2 + 1
            for k in range(i, j):
                ranks[order[k]] = rank
            i = j
        return ranks

    def spearman(a, b):
        if len(a) < 3:
            return None
        x, y = average_ranks(a), average_ranks(b)
        mx, my = sum(x) / len(x), sum(y) / len(y)
        num = sum((u - mx) * (v - my) for u, v in zip(x, y))
        dx = sum((u - mx) ** 2 for u in x)
        dy = sum((v - my) ** 2 for v in y)
        return round(num / math.sqrt(dx * dy), 4) if dx and dy else None

    overlap_audit = {}
    for group_regions, group_name in (({"EU", "US"}, "core_eu_us"), ({"IT"}, "italy_extended")):
        group = [x for x in output if x["region"] in group_regions and x["momentum"]]
        matches_in_group = [x for x in group if x["iwmo_match"]]
        sorted_group = sorted(group, key=lambda x: x["momentum"]["momentum_score_proxy"], reverse=True)
        buckets = {}
        for pct in (10, 20, 30):
            size = math.ceil(len(group) * pct / 100)
            top = sorted_group[:size]
            hits = sum(1 for x in top if x["iwmo_match"])
            buckets[str(pct)] = {
                "top_n": size, "iwmo_hits": hits,
                "recall_pct": round(hits / len(matches_in_group) * 100, 1) if matches_in_group else None,
                "precision_pct": round(hits / size * 100, 1) if size else None,
            }
        weighted = [x for x in matches_in_group if x.get("iwmo_weight_pct") is not None]
        overlap_audit[group_name] = {
            "scored_universe": len(group),
            "iwmo_matches_with_score": len(matches_in_group),
            "median_match_rank": (lambda r: (r[(len(r)-1)//2] + r[len(r)//2]) / 2)(sorted(x["momentum_rank_in_universe"] for x in matches_in_group)) if matches_in_group else None,
            "top_buckets": buckets,
            "spearman_score_vs_iwmo_weight": spearman(
                [x["momentum"]["z_momentum_proxy"] for x in weighted],
                [float(x["iwmo_weight_pct"]) for x in weighted]
            ),
            "weighted_matches": len(weighted),
        }

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "azionario_generated_at": generated,
        "iwmo_snapshot_at": iwmo.get("downloaded_at"),
        "iwmo_source": iwmo.get("source_url"),
        "iwmo_source_status": iwmo.get("source_status"),
        "universe": "AZIONARIO region EU + IT + US; equity tabs only; deduplicated by ticker",
        "universe_count": len(stocks),
        "iwmo_holdings_count": len(holdings),
        "iwmo_total_line_items_count": len(all_holdings),
        "matched_to_iwmo_count": len(matched),
        "unmatched_candidate_count": len(eligible),
        "core_candidate_count": len(core_eligible),
        "italy_extended_candidate_count": len(italy_eligible),
        "charts_calculated": len(results),
        "chart_errors": len(errors),
        "overlap_audit": overlap_audit,
        "method": {
            "description": "Independent candidate radar; not an MSCI replication or official MSCI score.",
            "returns": "6m and 12m price returns ending at T-1 month, approximate trading-session offsets.",
            "risk_adjustment": "Return divided by annualized volatility estimated from about 1 year of weekly sampled daily closes.",
            "score": "Cross-sectional z-scores of risk-adjusted 6m and 12m returns, equal weighted; final z-score clipped to +/-3 and transformed as MSCI-style score.",
            "limitations": [
                "AZIONARIO EU/IT/US universe is not the historical MSCI World Parent universe.",
                "Chart history is about 1.5 years, not the 3-year weekly volatility required by MSCI.",
                "No local risk-free rate subtraction, Parent Index market-cap weights, MSCI buffers, issuer caps or historical membership.",
                "A title outside IWMO is not necessarily an MSCI-eligible title or a rejected MSCI candidate.",
                "Ticker/name matching is conservative and may leave unmatched holdings or candidates."
            ]
        },
        "top_missing_candidates": core_eligible[:200],
        "core_candidates": core_eligible[:200],
        "italy_extended_candidates": italy_eligible[:200],
        "matched_iwmo_sample": held[:100],
        "all_equities": output,
        "chart_errors_sample": dict(list(errors.items())[:100]),
    }
    (OUT / "azionario_candidates.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT / "azionario_candidates.csv").open("w", newline="", encoding="utf-8-sig") as f:
        fields = ["candidate_rank", "ticker", "name", "region", "country", "sector", "momentum_rank_in_universe", "momentum_universe_size", "iwmo_weight_pct",
                  "return_6m_ex_last_month_pct", "return_12m_ex_last_month_pct",
                  "volatility_approx_1y_pct", "z_momentum_proxy", "momentum_score_proxy",
                  "azionario_signal", "azionario_score", "iwmo_match", "price_asof"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in eligible:
            m = row["momentum"] or {}
            w.writerow({**{k: row.get(k) for k in fields},
                        **{k: m.get(k) for k in fields if k in m}})
    print(f"Saved {len(eligible)} missing candidates; calculated {len(results)}/{len(stocks)} charts; matched to IWMO {len(matched)}; errors {len(errors)}")


if __name__ == "__main__":
    main()
