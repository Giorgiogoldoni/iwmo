#!/usr/bin/env python3
"""Point-in-time predictive model for the next IWMO constituent review.

Training episodes:
  2026-04-30 features -> 2026-06-30 official IWMO holdings
  2026-09-30 features -> 2026-11-30 official IWMO holdings (strict temporal holdout)

Inference:
  2026-11-30 features -> next review, using only 2026-09-30 prior holdings.
No target-date holdings, current membership, or target weights enter the features.
"""
from __future__ import annotations
import csv, json, math, re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score, log_loss, brier_score_loss, mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path("holdings")
OUT_JSON = ROOT / "iwmo_predictive_model.json"
OUT_CSV = ROOT / "iwmo_predictive_model.csv"
WEIGHT_FEATURES = [
    "rank_pct", "momentum_z", "risk_adjusted_6m", "risk_adjusted_12m",
    "momentum_acceleration", "momentum_gap_pct", "parent_weight_pct",
    "log_parent_weight", "volatility_3y_pct", "previous_weight_pct",
]
FEATURES = [
    "rank_pct", "momentum_z", "risk_adjusted_6m", "risk_adjusted_12m",
    "momentum_acceleration", "momentum_gap_pct", "parent_weight_pct",
    "log_parent_weight", "volatility_3y_pct", "prior_member", "prior_weight_pct",
]
N_TARGET = 347


def norm(v):
    return re.sub(r"[^A-Z0-9]", "", str(v or "").upper())


def key(row):
    isin = norm(row.get("isin") or row.get("ISIN"))
    if isin:
        return "ISIN:" + isin
    ticker = norm(row.get("ticker") or row.get("Issuer Ticker"))
    exchange = norm(row.get("exchange") or row.get("Exchange"))
    name = norm(row.get("name") or row.get("Name"))
    if ticker and exchange:
        return "TICKEREX:" + ticker + "|" + exchange
    return "TN:" + ticker + "|" + name if ticker and name else ("T:" + ticker if ticker else "N:" + name)


def aliases(row):
    out = []
    isin = norm(row.get("isin") or row.get("ISIN"))
    ticker = norm(row.get("ticker") or row.get("Issuer Ticker"))
    exchange = norm(row.get("exchange") or row.get("Exchange"))
    name = norm(row.get("name") or row.get("Name"))
    if isin: out.append("ISIN:" + isin)
    if ticker and exchange: out.append("TICKEREX:" + ticker + "|" + exchange)
    if ticker and name: out.append("TN:" + ticker + "|" + name)
    if name: out.append("NAME:" + name)
    return out


def alias_index(rows, weighted=False):
    index = {}
    for row in rows:
        value = float(row.get("weight_pct") or 0.0) if weighted else True
        for alias in aliases(row):
            if alias not in index:
                index[alias] = value
            elif index[alias] != value:
                index[alias] = None
    return index


def resolve_alias(row, index):
    for alias in aliases(row):
        value = index.get(alias, "__missing__")
        if value != "__missing__" and value is not None:
            return value
    return None


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def equity_rows(snapshot):
    return [r for r in snapshot.get("holdings", [])
            if str(r.get("Asset Class") or "Equity").strip().lower() == "equity"]


def equity_keys(snapshot):
    rows = equity_rows(snapshot)
    return alias_index(rows), len(rows)


def prior_map(snapshot):
    return alias_index(equity_rows(snapshot), weighted=True)


def make_rows(doc, previous=None):
    rows = doc.get("holdings", [])
    n = max(1, len(rows))
    out = []
    for r in rows:
        if str(r.get("asset_class") or r.get("Asset Class") or "Equity").lower() != "equity":
            continue
        k = key(r)
        if not k:
            continue
        prior_weight = None
        prior_member = None
        if previous is not None:
            matched_weight = resolve_alias(r, previous)
            prior_weight = float(matched_weight or 0.0)
            prior_member = 1.0 if matched_weight is not None else 0.0
        elif "in_previous_iwmo" in r:
            prior_member = 1.0 if r.get("in_previous_iwmo") else 0.0
            prior_weight = float(r.get("previous_iwmo_weight_pct") or 0.0)
        else:
            prior_member = 0.0
            prior_weight = 0.0

        rank = r.get("proxy_rank")
        if rank is None:
            rank = r.get("momentum_rank")
        try:
            rank_pct = float(rank) / n if rank is not None else 1.0
        except (TypeError, ValueError):
            rank_pct = 1.0

        def num(name):
            try:
                v = float(r.get(name))
                return v if math.isfinite(v) else None
            except (TypeError, ValueError):
                return None

        ra6, ra12 = num("risk_adjusted_6m"), num("risk_adjusted_12m")
        m6, m12 = num("momentum_6m_pct"), num("momentum_12m_pct")
        parent = num("parent_weight_pct")
        vol = num("volatility_3y_pct")
        mz = num("momentum_z")
        if mz is None:
            mz = num("momentum_z_winsorized")
        if mz is None:
            mz = num("momentum_score_proxy")
            if mz is not None:
                mz -= 1.0
        parent = max(parent or 0.0, 1e-8)
        feats = {
            "rank_pct": rank_pct,
            "momentum_z": mz,
            "risk_adjusted_6m": ra6,
            "risk_adjusted_12m": ra12,
            "momentum_acceleration": (ra6 - ra12) if ra6 is not None and ra12 is not None else None,
            "momentum_gap_pct": (m6 - m12) if m6 is not None and m12 is not None else None,
            "parent_weight_pct": parent,
            "log_parent_weight": math.log(parent),
            "volatility_3y_pct": vol,
            "prior_member": prior_member,
            "prior_weight_pct": prior_weight,
        }
        out.append({
            "key": k, "ticker": r.get("ticker"), "name": r.get("name"),
            "isin": r.get("isin"), "sector": r.get("sector") or r.get("Sector"),
            "observed_weight_pct": num("actual_iwmo_weight_pct"),
            "has_momentum_data": bool(rank is not None and ra6 is not None and ra12 is not None and mz is not None),
            "features": feats,
        })
    return out


def make_model():
    return Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
        ("logit", LogisticRegression(C=0.12, max_iter=3000, solver="lbfgs")),
    ])


def matrix(rows):
    return np.asarray([[r["features"].get(f) for f in FEATURES] for r in rows], dtype=float)


def labels(rows, target_aliases):
    return np.asarray([1 if resolve_alias(r, target_aliases) is True else 0 for r in rows], dtype=int)


def topn_metrics(rows, y, scores, n):
    n = min(max(1, int(n)), len(rows))
    order = np.argsort(-np.asarray(scores))[:n]
    chosen = set(order.tolist())
    actual = set(np.where(y == 1)[0].tolist())
    tp = len(chosen & actual)
    precision = tp / n if n else 0.0
    recall = tp / len(actual) if actual else 0.0
    return {
        "selected": n, "true_positives": tp,
        "precision_pct": round(100 * precision, 2),
        "recall_pct": round(100 * recall, 2),
        "f1_pct": round(100 * (2 * precision * recall / (precision + recall)) if precision + recall else 0, 2),
    }


def baseline_scores(rows, mode, target_n=None):
    if mode == "rank":
        return np.asarray([-r["features"]["rank_pct"] for r in rows])
    if mode == "persistence":
        return np.asarray([r["features"]["prior_member"] for r in rows])
    # MSCI-style buffer proxy: retain prior constituents inside the 150% rank band,
    # then fill remaining places with the best-ranked non-retained names.
    n = min(max(1, int(target_n or 347)), len(rows))
    rank_order = sorted(range(len(rows)), key=lambda i: rows[i]["features"]["rank_pct"])
    band = 1.5 * n / max(1, len(rows))
    retained = [i for i in rank_order
                if rows[i]["features"]["prior_member"] and rows[i]["features"]["rank_pct"] <= band]
    chosen = retained[:n]
    if len(chosen) < n:
        chosen_set = set(chosen)
        chosen.extend(i for i in rank_order if i not in chosen_set and len(chosen) < n)
    scores = np.zeros(len(rows), dtype=float)
    scores[chosen] = 1.0
    return scores


def weight_sample(rows, target_weights, previous_mode):
    X, y, selected = [], [], []
    for row in rows:
        if previous_mode == "embedded_prior":
            previous_weight = float(row["features"]["prior_weight_pct"] or 0.0)
        else:
            previous_weight = float(row.get("observed_weight_pct") or 0.0)
        target_weight = resolve_alias(row, target_weights)
        if previous_weight <= 0 or target_weight is None or float(target_weight) <= 0:
            continue
        f = row["features"]
        values = [
            f["rank_pct"], f["momentum_z"], f["risk_adjusted_6m"],
            f["risk_adjusted_12m"], f["momentum_acceleration"],
            f["momentum_gap_pct"], f["parent_weight_pct"],
            f["log_parent_weight"], f["volatility_3y_pct"], previous_weight,
        ]
        X.append(values)
        y.append(math.log(float(target_weight) / previous_weight))
        selected.append(row)
    return np.asarray(X, dtype=float), np.asarray(y, dtype=float), selected


def make_weight_model():
    return Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
        ("ridge", Ridge(alpha=20.0)),
    ])


def weight_metrics(y, pred):
    if len(y) == 0:
        return {"n": 0}
    baseline = np.zeros_like(y)
    corr = float(np.corrcoef(y, pred)[0, 1]) if len(y) > 2 and np.std(y) > 0 and np.std(pred) > 0 else None
    moved = np.abs(y) >= 0.02
    direction = float(np.mean(np.sign(y[moved]) == np.sign(pred[moved]))) if np.any(moved) else None
    return {
        "n": int(len(y)),
        "model_mae_log_change": round(float(mean_absolute_error(y, pred)), 5),
        "persistence_mae_log_change": round(float(mean_absolute_error(y, baseline)), 5),
        "model_rmse_log_change": round(float(np.sqrt(mean_squared_error(y, pred))), 5),
        "persistence_rmse_log_change": round(float(np.sqrt(mean_squared_error(y, baseline))), 5),
        "correlation_actual_vs_predicted": round(corr, 4) if corr is not None else None,
        "direction_accuracy_on_moves_pct": round(direction * 100, 2) if direction is not None else None,
        "material_moves": int(np.sum(moved)),
    }


def eval_episode(name, feature_rows, target_keys, target_count, model):
    y = labels(feature_rows, target_keys)
    X = matrix(feature_rows)
    model.fit(X, y)
    p = model.predict_proba(X)[:, 1]
    n = int(y.sum())
    out = {
        "episode": name, "universe": len(feature_rows),
        "actual_constituents_in_universe": n,
        "target_coverage_pct": round(100 * n / max(1, target_count), 2),
        "model": topn_metrics(feature_rows, y, p, n),
        "rank_only": topn_metrics(feature_rows, y, baseline_scores(feature_rows, "rank", n), n),
        "prior_membership_only": topn_metrics(feature_rows, y, baseline_scores(feature_rows, "persistence", n), n),
        "buffer_plus_rank": topn_metrics(feature_rows, y, baseline_scores(feature_rows, "buffer", n), n),
        "auc": round(float(roc_auc_score(y, p)), 4) if len(np.unique(y)) == 2 else None,
        "log_loss": round(float(log_loss(y, np.clip(p, 1e-6, 1-1e-6))), 5),
        "brier": round(float(brier_score_loss(y, p)), 5),
    }
    return out


def main():
    # Apr point-in-time signals predict the June official holdings.
    apr_doc = load_json(ROOT / "review_may2026.json")
    jun_snap = load_json(ROOT / "snapshots/20260630.json")
    apr_rows = make_rows(apr_doc)  # previous membership is embedded in the April review file
    jun_keys, jun_count = equity_keys(jun_snap)

    # Sep point-in-time signals predict the Nov official holdings.
    sep_doc = load_json(ROOT / "historical_model_20260930.json")
    jun_prior = prior_map(jun_snap)
    sep_rows = make_rows(sep_doc, previous=jun_prior)
    nov_snap = load_json(ROOT / "snapshots/20261130.json")
    nov_keys, nov_count = equity_keys(nov_snap)

    # Strict temporal holdout: fit only on Apr->Jun, score Sep->Nov.
    temporal_model = make_model()
    y_train = labels(apr_rows, jun_keys)
    temporal_model.fit(matrix(apr_rows), y_train)
    y_test = labels(sep_rows, nov_keys)
    p_test = temporal_model.predict_proba(matrix(sep_rows))[:, 1]
    n_test = int(y_test.sum())
    holdout = {
        "train_episode": "2026-04-30 signals -> 2026-06-30 holdings",
        "test_episode": "2026-09-30 signals -> 2026-11-30 holdings",
        "train_universe": len(apr_rows),
        "test_universe": len(sep_rows),
        "test_actual_constituents_in_universe": n_test,
        "test_target_coverage_pct": round(100*n_test/max(1,nov_count),2),
        "test_prior_members_in_universe": int(sum(r["features"]["prior_member"] for r in sep_rows)),
        "model": topn_metrics(sep_rows, y_test, p_test, n_test),
        "rank_only": topn_metrics(sep_rows, y_test, baseline_scores(sep_rows,"rank",n_test), n_test),
        "prior_membership_only": topn_metrics(sep_rows, y_test, baseline_scores(sep_rows,"persistence",n_test), n_test),
        "buffer_plus_rank": topn_metrics(sep_rows, y_test, baseline_scores(sep_rows,"buffer",n_test), n_test),
        "auc": round(float(roc_auc_score(y_test,p_test)),4) if len(np.unique(y_test))==2 else None,
        "log_loss": round(float(log_loss(y_test,np.clip(p_test,1e-6,1-1e-6))),5),
        "brier": round(float(brier_score_loss(y_test,p_test)),5),
    }

    # Separate weight-change test on continuing constituents only.
    jun_weights = prior_map(jun_snap)
    nov_weights = prior_map(nov_snap)
    Xw_train, yw_train, _ = weight_sample(apr_rows, jun_weights, "embedded_prior")
    Xw_test, yw_test, sep_weight_rows = weight_sample(sep_rows, nov_weights, "observed")
    weight_test = {"train_n": int(len(yw_train)), "test_n": int(len(yw_test))}
    if len(yw_train) >= 20 and len(yw_test) >= 20:
        wm = make_weight_model()
        wm.fit(Xw_train, yw_train)
        pw = wm.predict(Xw_test)
        weight_test.update(weight_metrics(yw_test, pw))
    else:
        pw = np.zeros_like(yw_test)
        weight_test["status"] = "insufficient matched continuing holdings"

    # Refit on both historical transitions, then score the latest point-in-time file.
    latest_doc = load_json(ROOT / "review_nov2026.json")
    latest_rows = make_rows(latest_doc, previous=prior_map(nov_snap))  # Nov 30 holdings are the prior state for the next review
    train_rows = apr_rows + sep_rows
    train_y = np.concatenate([labels(apr_rows,jun_keys), labels(sep_rows,nov_keys)])
    final_model = make_model()
    final_model.fit(matrix(train_rows), train_y)
    latest_p = final_model.predict_proba(matrix(latest_rows))[:,1]
    Xw_apr, yw_apr, _ = weight_sample(apr_rows, jun_weights, "embedded_prior")
    Xw_sep, yw_sep, _ = weight_sample(sep_rows, nov_weights, "observed")
    Xw_all = np.vstack([Xw_apr, Xw_sep])
    yw_all = np.concatenate([yw_apr, yw_sep])
    final_weight_model = make_weight_model()
    if len(yw_all) >= 20:
        final_weight_model.fit(Xw_all, yw_all)
        Xw_latest, _, latest_weight_rows = weight_sample(latest_rows, nov_weights, "observed")
        latest_weight_predictions = final_weight_model.predict(Xw_latest) if len(Xw_latest) else np.asarray([])
    else:
        latest_weight_rows, latest_weight_predictions = [], np.asarray([])
    weight_by_key = {}
    for wr, change in zip(latest_weight_rows, latest_weight_predictions):
        weight_by_key[wr["key"]] = float(change)
    target_n = min(N_TARGET, len(latest_rows))
    order = np.argsort(-latest_p)
    selected = set(order[:target_n].tolist())
    ranked = []
    for idx, row in enumerate(latest_rows):
        prior = bool(row["features"]["prior_member"])
        pred_in = idx in selected
        ranked.append({
            "ticker": row["ticker"], "name": row["name"], "isin": row["isin"],
            "sector": row["sector"], "prior_member_nov_2026": prior,
            "prior_weight_pct_nov_2026": round(float(row["features"]["prior_weight_pct"] or 0),5),
            "predicted_probability": round(float(latest_p[idx]),6),
            "predicted_rank": int(np.where(order == idx)[0][0]) + 1,
            "data_status": "COMPLETE" if row["has_momentum_data"] else "INCOMPLETE",
            "prediction": ("RETAIN" if prior and pred_in else
                           "DATA_GAP" if prior and not pred_in and not row["has_momentum_data"] else
                           "EXIT_RISK" if prior and not pred_in else
                           "ENTRY_CANDIDATE" if pred_in and row["has_momentum_data"] else
                           "UNRANKED" if not row["has_momentum_data"] else "OUTSIDE"),
            "rank_pct": round(float(row["features"]["rank_pct"]),5),
            "momentum_z": row["features"]["momentum_z"],
            "momentum_acceleration": row["features"]["momentum_acceleration"],
            "parent_weight_pct": round(float(row["features"]["parent_weight_pct"]),6),
            "estimated_relative_weight_change_pct": round((math.exp(weight_by_key[row["key"]])-1)*100,2) if row["key"] in weight_by_key else None,
            "weight_direction": ("INCREASE" if weight_by_key.get(row["key"],0)>0.02 else
                                 "DECREASE" if weight_by_key.get(row["key"],0)<-0.02 else
                                 "FLAT") if row["key"] in weight_by_key else "NOT_CURRENT_HOLDING",
        })
    ranked.sort(key=lambda x:x["predicted_probability"], reverse=True)
    predictions = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "signal_as_of": latest_doc.get("as_of_date"),
        "target_review": "next official IWMO review after signal date; date not assumed",
        "target_constituents": target_n,
        "training_episodes": [
            {"signals_as_of":"2026-04-30","target_holdings_as_of":"2026-06-30"},
            {"signals_as_of":"2026-09-30","target_holdings_as_of":"2026-11-30"},
        ],
        "model": "regularized logistic regression; cross-sectional point-in-time features; C=0.12",
        "features": FEATURES,
        "strict_temporal_holdout": holdout,
        "weight_change_holdout": weight_test,
        "in_sample_diagnostics": [
            eval_episode("Apr->Jun (training)",apr_rows,jun_keys,jun_count,make_model()),
            eval_episode("Sep->Nov (training)",sep_rows,nov_keys,nov_count,make_model()),
        ],
        "limitations": [
            "Only two independent historical review transitions are currently available; estimates are experimental.",
            "The strict holdout is one review cycle and cannot establish robust predictive superiority.",
            "The SWDA proxy universe may omit or mismatch securities; target coverage is reported explicitly.",
            "The model predicts constituent membership, not yet the magnitude or direction of each holding-weight change.",
            "No claim is made that this reproduces undisclosed BlackRock implementation details.",
            "Do not use the output as an automatic trading instruction.",
        ],
        "summary": {
            "predicted_retain": sum(1 for x in ranked if x["prediction"]=="RETAIN"),
            "predicted_exit_risk": sum(1 for x in ranked if x["prediction"]=="EXIT_RISK"),
            "entry_candidates": sum(1 for x in ranked if x["prediction"]=="ENTRY_CANDIDATE"),
            "data_gap_prior_members": sum(1 for x in ranked if x["prediction"]=="DATA_GAP"),
            "unranked_non_members": sum(1 for x in ranked if x["prediction"]=="UNRANKED"),
            "latest_universe": len(ranked),
            "prior_members_in_latest_universe": int(sum(r["features"]["prior_member"] for r in latest_rows)),
            "weight_increase_signals": sum(1 for x in ranked if x["weight_direction"]=="INCREASE"),
            "weight_decrease_signals": sum(1 for x in ranked if x["weight_direction"]=="DECREASE"),
        },
        "predictions": ranked,
    }
    OUT_JSON.parent.mkdir(exist_ok=True, parents=True)
    OUT_JSON.write_text(json.dumps(predictions,ensure_ascii=False,indent=2),encoding="utf-8")
    fields=list(ranked[0].keys()) if ranked else []
    with OUT_CSV.open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(ranked)
    print(json.dumps({"holdout":holdout,"summary":predictions["summary"],"json":str(OUT_JSON),"csv":str(OUT_CSV)},ensure_ascii=False))


if __name__ == "__main__":
    main()
