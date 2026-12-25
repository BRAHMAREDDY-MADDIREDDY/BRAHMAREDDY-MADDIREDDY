# Retail forecasting interview drill (40 minutes)

AI-assisted learning exercise. Run and alter the code yourself. Do not claim independent project authorship or production results from this supplied prototype.

## 0–10 minutes — trace the data and baseline

Read `synthetic()` and `make_examples()` in `forecast.py`. Identify the grain of the dataset and why the first 28 days of each series are excluded from modelling. Run the tests and CLI. Pick a store and SKU from `output/synthetic_demand.csv`; locate a test date and the observation exactly seven days before it. Verify the baseline in `output/test_forecasts.csv`.

**Explain:** Why is a seasonal naive baseline better than comparing with a random forecast? What happens on a promotion day if last week was not a promotion?

## 10–20 minutes — SQL metric practice

Load `output/test_forecasts.csv` into a temporary PostgreSQL table or use SQLite via the command-line client. For SQLite:

```sql
CREATE TABLE test_forecasts (
  date TEXT, store TEXT, sku TEXT, actual_demand INTEGER,
  seasonal_naive REAL, ridge REAL,
  PRIMARY KEY (date, store, sku)
);
.mode csv
.import --skip 1 output/test_forecasts.csv test_forecasts
```

Write your own SQL query to calculate test WAPE per SKU for each model, total actual demand, and number of rows. A correct query weights the absolute error by summed demand rather than averaging per-row percentages. Use `NULLIF(SUM(actual_demand), 0)` to handle zero-demand groups. Then rank the SKUs by ridge WAPE.

Check: overall demand = 32,520 units across 504 rows for seed 42. A direct aggregation over all rows gives ridge WAPE about 0.0566 and baseline WAPE about 0.1350. The per-SKU groups need not have the same WAPE.

## 20–30 minutes — defend leakage safeguards

Read `split()`, `fit()`, and `evaluate()`. Explain, without looking at the code:

1. Why chronological boundaries instead of a random train/test split?
2. Which information is available at forecast time? Is a current promotion usable? Is current demand usable?
3. Why put the scaler inside the model pipeline instead of fitting it on all data?
4. Which partition chooses the ridge regularization value? Which partition is used once for final evaluation?
5. How does one-day-ahead rolling prediction differ from forecasting a whole month at once?

Run the leakage test directly:

```bash
python -m unittest discover -s tests -p test_forecast.py -k leak -v
```

Optional: implement an intentionally faulty rolling mean including the target day in a **local copy** only; observe the test failure, then revert. Never publish the leakage bug.

## 30–40 minutes — inventory trade-off

Trace `replenish()`. Change the quantile from 0.9 to 0.75 or 0.95 in a local experiment and compare fill rate, lost units, stockout series-days and mean ending stock. Do not choose the quantile by optimizing the test set; evaluate it on validation first, keeping a final untouched test set for your final comparison. Explain why a forecast with lower WAPE can still cause more stockout days.

Think through one missing real-world variable (supplier lead time, minimum order quantities, capacity, sale censoring) and describe how you would model it next.

## Official learning references

- [Scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html): chronological folds.
- [Scikit-learn Ridge regression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html): regularization and regression.
- [Scikit-learn common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html): prevention of data leakage.

## What to say honestly in an interview

“I used a supplied AI-assisted synthetic practice lab to study one-day-ahead demand forecasting. I ran the tests, reproduced the outputs, wrote the SQL aggregation myself, and can explain why the features do not leak target data.” Update that statement only after actually completing those activities.
