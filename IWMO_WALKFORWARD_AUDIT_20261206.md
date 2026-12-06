# IWMO — walk-forward audit of archived review reconstructions

Generated: 2026-12-06T08:40:43.693277+00:00

## Scope

Three signal/target pairs already archived in the repository are evaluated independently. No model is refit and no parameter is tuned on these target holdings.

| Signal date | Target IWMO snapshot | Prior IWMO snapshot | Parent rows |
|---|---|---|---:|
| 2026-04-30 | 2026-06-30 | 2026-03-31 | 1308 |
| 2026-09-30 | 2026-09-30 | 2026-06-30 | 1247 |
| 2026-11-30 | 2026-11-30 | 2026-09-30 | 1211 |

## Membership classification

Metrics are computed across the available SWDA Parent proxy universe. The persistence baseline predicts that every previous IWMO holding remains; pure rank and rank+buffer use the archived reconstruction.

| Period | Method | Precision | Recall | F1 |
|---|---|---:|---:|---:|
| 2026-04-30 → 2026-06-30 | Previous membership | 69.80% | 71.85% | 70.81% |
| 2026-04-30 → 2026-06-30 | Pure momentum rank | 79.71% | 81.82% | 80.75% |
| 2026-04-30 → 2026-06-30 | Rank + buffer | 79.14% | 81.23% | 80.17% |
| 2026-09-30 → 2026-09-30 | Previous membership | 72.49% | 72.49% | 72.49% |
| 2026-09-30 → 2026-09-30 | Pure momentum rank | 70.03% | 69.63% | 69.83% |
| 2026-09-30 → 2026-09-30 | Rank + buffer | 78.39% | 77.94% | 78.16% |
| 2026-11-30 → 2026-11-30 | Previous membership | 69.88% | 68.29% | 69.08% |
| 2026-11-30 → 2026-11-30 | Pure momentum rank | 83.86% | 83.14% | 83.50% |
| 2026-11-30 → 2026-11-30 | Rank + buffer | 91.93% | 91.14% | 91.54% |

### Mean across the three periods (period-weighted equally)

| Method | Precision | Recall | F1 |
|---|---:|---:|---:|
| Previous membership | 70.73% | 70.88% | 70.79% |
| Pure momentum rank | 77.87% | 78.20% | 78.03% |
| Rank + buffer | 83.15% | 83.44% | 83.29% |

## Data-integrity checks

- 2026-04-30: Matched actual IWMO weights sum to 100.895%, above 100.5%; investigate duplicate security mapping.
- 2026-09-30: Matched actual IWMO weights sum to 101.085%, above 100.5%; investigate duplicate security mapping.
- 2026-09-30: Matched previous IWMO weights sum to 100.826%, above 100.5%; investigate duplicate security mapping.
- 2026-11-30: matched IWMO weights do not exceed the 100.5% guardrail

## Weight distribution errors

Weights are normalized to 100% over the securities matched to the historical SWDA Parent proxy. Errors are cross-sectional MAE/RMSE in percentage points; lower is better. The persistence baseline holds prior weights unchanged.

| Signal → target | Previous-weight persistence MAE | Parent×Momentum MAE | Buffer MAE | Buffer + 50% partial-turnover MAE |
|---|---:|---:|---:|---:|
| 2026-04-30 → 2026-06-30 | 0.0627 | 0.0411 | 0.0463 | 0.0474 |
| 2026-09-30 → 2026-09-30 | 0.0328 | 0.0501 | 0.0392 | 0.0248 |
| 2026-11-30 → 2026-11-30 | 0.0603 | 0.0348 | 0.0281 | 0.0149 |

## Interpretation and limitations

- This is a genuine time-ordered comparison of archived signal dates and later holdings snapshots, but it contains only three periods; it is not enough to claim robust predictive power.
- The April signal is compared with the June 30 holdings snapshot. That snapshot is later than the review signal and may include post-review drift.
- The September and November signal calculations exclude the latest month of prices, so the price signal ends before the corresponding month-end holdings snapshot. The Parent universe itself is still a SWDA proxy.
- The simple weight-persistence baseline is not yet adjusted for each security's total return and currency movement. A model must beat a drift-adjusted persistence baseline before its weight forecasts can be accepted.
- The 50% partial-turnover calculation is a stated methodology hypothesis. Strong same-period weight fit does not prove that MSCI/BlackRock used exactly this implementation.
- ETF holdings are not identical to index constituents; optimized sampling, cash, corporate actions, currency translation and reporting timing can all affect observed weights.

**Decision:** this audit expands the evidence base but does not certify the model as operational. The next required test is price/FX-drift-adjusted persistence, followed by additional independently archived quarterly snapshots.
