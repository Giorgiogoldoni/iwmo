# IWMO predictive model — Phase 2 specification

Updated: 2026-12-06

## Current decision

The Phase 1 walk-forward audit is diagnostic only. It does **not** certify an operational predictor and must not be presented as a live buy/sell or rebalance forecast.

The current audit reports mean membership F1 of 83.29% for rank + buffer versus 70.79% for previous-membership persistence across three evaluated periods. This is encouraging but not sufficient:
- only three observations are available;
- the universe is an SWDA Parent proxy, not the complete eligible global equity universe;
- April 2026 matched actual weights sum to 100.895% and September 2026 to 101.085%, signalling unresolved duplicate/security mapping;
- the September and November signal/target labels are same month-end, even though price signals exclude the latest month; these are not clean independent forward rebalance tests;
- the weight baseline does not yet account for total-return and FX drift.

## Mandatory next experiment: drift-adjusted persistence

For each security held at review date t, compute the passive expected target weight before attributing any change to BlackRock:

w_drift_i = w_i,t * (1 + TR_i,t→T in fund base currency) / sum_j[w_j,t * (1 + TR_j,t→T)]

Use total-return prices where available, corporate-action-adjusted data, and FX conversion into the fund base currency. The comparison target must be a later official BlackRock holdings snapshot T. Never use prices or holdings published after t to construct the signal at t.

Evaluate three separate tasks:
1. **Membership:** entry/exit classification, with precision, recall, F1, balanced accuracy and confusion counts.
2. **Active weight decisions:** target weight minus drift-adjusted passive weight; score direction (increase/decrease/unchanged), MAE/RMSE in percentage points, rank correlation and sign accuracy.
3. **Turnover:** predict additions, removals and active weight changes separately; report predicted versus realized one-way turnover.

Compare every candidate against:
- previous membership persistence;
- drift-adjusted previous-weight persistence;
- pure momentum ranking;
- rank + entry/exit buffer;
- momentum score blended with drift-adjusted weights.

## Data integrity gates

- Match securities by exact ISIN first. Never merge different share classes or listings by company name alone.
- If ISIN is absent, allow only a reviewed exact security alias (ticker + exchange + currency or equivalent unique identifier); ambiguous matches remain unmatched.
- Deduplicate before aggregating weights.
- Report source row count, unique ISIN count, duplicate count, matched/unmatched count, equity weight total and cash/derivative/other weight separately.
- Do not normalize away a reconciliation error. Actual official holdings must reconcile to the reported fund weight within a documented tolerance before a period is eligible for model scoring.
- Use only official BlackRock holdings snapshots as target labels. The SWDA Parent proxy may be used for candidate-universe exploration, but it must be explicitly labelled as a proxy and cannot stand in for the true eligible universe.

## Validation design

- Require at least 8 genuinely forward, non-overlapping review-to-holdings observations before considering operational use; target 12 or more.
- Each fold is chronological. Freeze parameters before scoring the next fold; no tuning on the target snapshot.
- Use the actual review date as information cut-off and a later holdings date as target. Exclude same-date signal/target rows from predictive performance claims.
- Publish per-period and pooled metrics, confidence intervals where feasible, and results by market/sector/capitalization bucket.
- A model is accepted only if it improves on drift-adjusted persistence on active-weight direction and error, while retaining competitive entry/exit precision and recall across most folds. A strong average driven by one period is not sufficient.

## Forecast output contract

For each security, publish:
- ISIN, issuer, listing/exchange and currency;
- current official IWMO weight and snapshot date;
- momentum horizons and score/rank as-of the signal date;
- estimated entry probability / exit probability;
- probability of weight increase / decrease;
- estimated active weight change versus drift-only;
- confidence tier and key drivers;
- explicit data-quality flag.

The dashboard must distinguish **market drift** from **estimated BlackRock active decision**. Forecasts are research signals, not confirmed BlackRock intentions.

## Immediate work order

1. Resolve the April and September duplicate mappings and re-run reconciliation.
2. Obtain later official BlackRock target snapshots for additional genuinely forward folds.
3. Add total-return and FX drift to the persistence baseline.
4. Only then tune and evaluate entry/exit buffers and active-weight forecasts.
5. Keep the model marked EXPERIMENTAL until all acceptance gates pass.