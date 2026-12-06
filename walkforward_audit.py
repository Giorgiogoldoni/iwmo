#!/usr/bin/env python3
"""Aggregate point-in-time IWMO review reconstructions into a walk-forward audit.

This does not refit a model. It compares each archived signal with its later
BlackRock holdings target and reports simple persistence/ranking baselines.
"""
import json
import math
from pathlib import Path
from datetime import datetime, timezone

PERIODS = [
    ("2026-04-30", "2026-06-30", "holdings/review_may2026.json"),
    ("2026-09-30", "2026-09-30", "holdings/review_sep2026.json"),
    ("2026-11-30", "2026-11-30", "holdings/review_nov2026.json"),
]
OUT_JSON = Path("holdings/iwmo_walkforward_audit.json")
OUT_MD = Path("IWMO_WALKFORWARD_AUDIT_20261206.md")


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else 0.0
    except (TypeError, ValueError):
        return 0.0


def score_membership(predicted, actual):
    tp = sum(p and a for p, a in zip(predicted, actual))
    fp = sum(p and not a for p, a in zip(predicted, actual))
    fn = sum((not p) and a for p, a in zip(predicted, actual))
    tn = sum((not p) and (not a) for p, a in zip(predicted, actual))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision_pct": precision * 100, "recall_pct": recall * 100,
            "f1_pct": f1 * 100}


def weight_metrics(pred, actual):
    if not pred:
        return {}
    errors = [p - a for p, a in zip(pred, actual)]
    mae = sum(abs(e) for e in errors) / len(errors)
    rmse = math.sqrt(sum(e * e for e in errors) / len(errors))
    mp, ma = sum(pred) / len(pred), sum(actual) / len(actual)
    cov = sum((p-mp)*(a-ma) for p, a in zip(pred, actual))
    vp = sum((p-mp)**2 for p in pred)
    va = sum((a-ma)**2 for a in actual)
    corr = cov / math.sqrt(vp*va) if vp > 0 and va > 0 else None
    return {"mae_pp": mae, "rmse_pp": rmse, "correlation": corr}


def evaluate(signal_date, target_date, path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = doc.get("holdings", [])
    if not rows:
        raise ValueError(f"No holdings rows in {path}")
    actual = [num(x.get("actual_iwmo_weight_pct")) for x in rows]
    previous = [num(x.get("previous_iwmo_weight_pct")) for x in rows]
    pure = [num(x.get("pure_proforma_weight_pct")) for x in rows]
    buffered = [num(x.get("buffer_proforma_weight_pct")) for x in rows]
    partial = [num(x.get("buffer_partial50_weight_pct")) for x in rows]
    actual_total, previous_total = sum(actual), sum(previous)
    integrity_warnings = []
    if actual_total > 100.5:
        integrity_warnings.append(f"Matched actual IWMO weights sum to {actual_total:.3f}%, above 100.5%; investigate duplicate security mapping.")
    if previous_total > 100.5:
        integrity_warnings.append(f"Matched previous IWMO weights sum to {previous_total:.3f}%, above 100.5%; investigate duplicate security mapping.")
    # Normalize the matched universe to 100% to compare weight distributions.
    actual_n = [x * 100 / actual_total for x in actual] if actual_total else actual
    previous_n = [x * 100 / previous_total for x in previous] if previous_total else previous
    pure_total, buffered_total, partial_total = sum(pure), sum(buffered), sum(partial)
    pure_n = [x * 100 / pure_total for x in pure] if pure_total else pure
    buffered_n = [x * 100 / buffered_total for x in buffered] if buffered_total else buffered
    partial_n = [x * 100 / partial_total for x in partial] if partial_total else partial
    actual_member = [x > 0 for x in actual]
    previous_member = [x > 0 for x in previous]
    pure_member = [num(x.get("pure_proforma_weight_pct")) > 0 for x in rows]
    buffered_member = [num(x.get("buffer_proforma_weight_pct")) > 0 for x in rows]
    return {
        "signal_date": signal_date, "target_holdings_date": doc.get("actual_holdings_as_of_date", target_date),
        "previous_holdings_date": (doc.get("metrics") or {}).get("previous_holdings_date"),
        "file": path, "parent_rows": len(rows),
        "matched_actual_equity_weight_pct": actual_total,
        "matched_previous_equity_weight_pct": previous_total,
        "data_integrity_warnings": integrity_warnings,
        "model_weight_totals_pct": {"pure": pure_total, "buffer": buffered_total, "partial50": partial_total},
        "membership": {
            "previous_persistence": score_membership(previous_member, actual_member),
            "pure_rank": score_membership(pure_member, actual_member),
            "rank_buffer": score_membership(buffered_member, actual_member),
        },
        "weight_error_full_parent_universe_pp": {
            "previous_weight_persistence": weight_metrics(previous_n, actual_n),
            "parent_momentum_pure": weight_metrics(pure_n, actual_n),
            "parent_momentum_buffer": weight_metrics(buffered_n, actual_n),
            "buffer_plus_partial50": weight_metrics(partial_n, actual_n),
        },
        "caveats": [
            "SWDA is a proxy for the MSCI World Parent universe, not official MSCI constituents and float-adjusted weights.",
            "Previous IWMO ETF holdings proxy prior index membership; ETF sampling can differ from index membership.",
            "The persistence benchmark holds previous weights unchanged; it is not yet drift-adjusted for security total returns and FX.",
            "The partial-turnover model is a methodology proxy, not a proven MSCI implementation rule.",
            "May signal dated 2026-04-30 is compared with the available IWMO snapshot dated 2026-06-30; this is a later target snapshot, not an exact effective-date file.",
        ],
    }


def fmt(x, digits=2):
    return "n.d." if x is None else f"{x:.{digits}f}"


def main():
    periods = [evaluate(*p) for p in PERIODS]
    # Aggregate membership results by period, not by pooling securities (avoids
    # allowing the largest cross-section to dominate the summary).
    aggregate = {}
    for method in ("previous_persistence", "pure_rank", "rank_buffer"):
        vals = [p["membership"][method] for p in periods]
        aggregate[method] = {k: sum(v[k] for v in vals)/len(vals)
                             for k in ("precision_pct", "recall_pct", "f1_pct")}
    md = [
        "# IWMO — walk-forward audit of archived review reconstructions",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Scope",
        "",
        "Three signal/target pairs already archived in the repository are evaluated independently. "
        "No model is refit and no parameter is tuned on these target holdings.",
        "",
        "| Signal date | Target IWMO snapshot | Prior IWMO snapshot | Parent rows |",
        "|---|---|---|---:|",
    ]
    for p in periods:
        md.append(f"| {p['signal_date']} | {p['target_holdings_date']} | {p['previous_holdings_date']} | {p['parent_rows']} |")
    md += ["", "## Membership classification", "",
           "Metrics are computed across the available SWDA Parent proxy universe. The persistence baseline predicts that every previous IWMO holding remains; pure rank and rank+buffer use the archived reconstruction.",
           "", "| Period | Method | Precision | Recall | F1 |", "|---|---|---:|---:|---:|"]
    for p in periods:
        for method, label in (("previous_persistence", "Previous membership"),
                              ("pure_rank", "Pure momentum rank"),
                              ("rank_buffer", "Rank + buffer")):
            m = p["membership"][method]
            md.append(f"| {p['signal_date']} → {p['target_holdings_date']} | {label} | {m['precision_pct']:.2f}% | {m['recall_pct']:.2f}% | {m['f1_pct']:.2f}% |")
    md += ["", "### Mean across the three periods (period-weighted equally)", "",
           "| Method | Precision | Recall | F1 |", "|---|---:|---:|---:|"]
    labels = {"previous_persistence":"Previous membership", "pure_rank":"Pure momentum rank", "rank_buffer":"Rank + buffer"}
    for method, vals in aggregate.items():
        md.append(f"| {labels[method]} | {vals['precision_pct']:.2f}% | {vals['recall_pct']:.2f}% | {vals['f1_pct']:.2f}% |")
    md += ["", "## Data-integrity checks", ""]
    for p in periods:
        if p["data_integrity_warnings"]:
            for warning in p["data_integrity_warnings"]:
                md.append(f"- {p['signal_date']}: {warning}")
        else:
            md.append(f"- {p['signal_date']}: matched IWMO weights do not exceed the 100.5% guardrail")
    md += ["", "## Weight distribution errors", "",
           "Weights are normalized to 100% over the securities matched to the historical SWDA Parent proxy. Errors are cross-sectional MAE/RMSE in percentage points; lower is better. The persistence baseline holds prior weights unchanged.",
           "", "| Signal → target | Previous-weight persistence MAE | Parent×Momentum MAE | Buffer MAE | Buffer + 50% partial-turnover MAE |", "|---|---:|---:|---:|---:|"]
    for p in periods:
        w = p["weight_error_full_parent_universe_pp"]
        md.append(f"| {p['signal_date']} → {p['target_holdings_date']} | {fmt(w['previous_weight_persistence'].get('mae_pp'),4)} | {fmt(w['parent_momentum_pure'].get('mae_pp'),4)} | {fmt(w['parent_momentum_buffer'].get('mae_pp'),4)} | {fmt(w['buffer_plus_partial50'].get('mae_pp'),4)} |")
    md += ["", "## Interpretation and limitations", "",
           "- This is a genuine time-ordered comparison of archived signal dates and later holdings snapshots, but it contains only three periods; it is not enough to claim robust predictive power.",
           "- The April signal is compared with the June 30 holdings snapshot. That snapshot is later than the review signal and may include post-review drift.",
           "- The September and November signal calculations exclude the latest month of prices, so the price signal ends before the corresponding month-end holdings snapshot. The Parent universe itself is still a SWDA proxy.",
           "- The simple weight-persistence baseline is not yet adjusted for each security's total return and currency movement. A model must beat a drift-adjusted persistence baseline before its weight forecasts can be accepted.",
           "- The 50% partial-turnover calculation is a stated methodology hypothesis. Strong same-period weight fit does not prove that MSCI/BlackRock used exactly this implementation.",
           "- ETF holdings are not identical to index constituents; optimized sampling, cash, corporate actions, currency translation and reporting timing can all affect observed weights.",
           "",
           "**Decision:** this audit expands the evidence base but does not certify the model as operational. The next required test is price/FX-drift-adjusted persistence, followed by additional independently archived quarterly snapshots.",
           ""]
    OUT_JSON.write_text(json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
                                    "periods": periods, "equal_period_mean_membership": aggregate},
                                   ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
