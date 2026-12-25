# Retail demand forecasting & replenishment lab

**AI-assisted educational prototype, using entirely synthetic data.** Created as an interview-practice exercise for demand forecasting, data engineering and inventory analytics. It is not a retailer's model, business system, or evidence of independently delivered professional work.

## Problem

A retail planning team needs to forecast tomorrow's unconstrained demand for every store and product, then decide how much stock to replenish. Compare a simple weekly seasonal baseline with an interpretable model, and examine the downstream inventory trade-off.

### Approach

- 3 stores × 4 product SKUs × 294 days = 3,528 synthetic observations. Grain: one store/SKU/day, with simulated day-of-week effects, trend, promotions and noise.
- A 28-day warm-up enables lagged features. **Training:** days 28–209 (2,184 rows); **validation:** days 210–251 (504 rows); **test:** days 252–293 (504 rows).
- Baseline = observed demand seven days ago. Ridge regression uses lagged demand (1, 7, 14 and 28 days), previous 7/28-day means, weekday, series identity, trend and a **promotion flag assumed known before the day begins**.
- A scikit-learn scaling/model pipeline is fitted only on the training partition. Select regularization on validation WAPE, refit on train + validation, then evaluate on the untouched test partition. Forecasts are one day ahead, with the previous day's actual demand available before each new forecast; this is not a 42-day fixed-origin forecast.
- Evaluate MAE, WAPE and signed bias globally and by store/SKU. Inventory simulation uses per-model safety margins derived from validation residuals, not test demand. An idealized one-day lead time and unconstrained replenishment let us quantify fill rate, lost units and inventory.

## Run locally

Python 3.11 or 3.12. From this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python forecast.py --seed 42 --out output
```

On Windows use `.venv\\Scripts\\activate` instead. Generated files:

- `output/synthetic_demand.csv`: daily source observations
- `output/test_forecasts.csv`: actual demand and two model predictions for each test row
- `output/report.json`: partitions, metrics, per-series results and stock simulation

## Example results, seed 42

This run was tested locally with Python 3.12 and the pinned dependencies; 14 tests passed. Floating-point results may differ slightly on other platforms.

| Test metric | Weekly seasonal naive | Ridge |
|---|---:|---:|
| MAE (units, lower is better) | 8.71 | 3.65 |
| Weighted absolute percentage error | 13.50% | 5.66% |
| Signed forecast bias | −0.30% | −2.71% |
| Inventory fill rate | 99.53% | 99.54% |
| Lost units | 152 | 151 |
| Mean end-of-day stock per series (units) | 18.11 | 4.93 |
| Series-days with any lost sales | 32 | 61 |

Ridge was more accurate on this synthetic test set and maintained approximately the same **unit** fill rate with lower average ending stock. However, the smaller margin led to more days with at least one lost sale and more negative aggregate forecast bias. This is a trade-off, not a recommendation to deploy. Per-series performance, costs and acceptable service frequency also matter. The published results are for **one generated scenario**, not an empirical retailer benchmark.

## What the tests check

- deterministic data, row grain, chronological date boundaries;
- lag and rolling features use only past target values and the correct series;
- changing today's and future demand cannot change today's forecast features;
- known promotion can change the known exogenous feature without altering demand history;
- duplicate and missing dates fail;
- metric shape, finite/nonnegative values, zero-volume handling and expected formulas;
- replenishment stock conservation, service rate bounds, and end-to-end report shape.

See [the 40-minute guided exercise](docs/walkthrough.md) to reproduce the experiment, query error by SKU and explain the design in an interview.

### Limitations

There is no real customer, SKU, stockout history, sensitive data or demand signal. Historical demand is fully observed, unlike sales censored by stockouts. Promotions are scheduled in advance; no historical forecast revisions, supplier capacity, lead-time variability, costs, multi-day replenishment, new-product cold starts or hierarchical forecast reconciliation are modelled. Safety margins are pooled across products, calibrated once on validation, and not formal prediction intervals. The final model refit can change residuals, so this simple calibration is only illustrative. Add realistic constraints, multiple chronological folds and independent data before drawing business conclusions.
