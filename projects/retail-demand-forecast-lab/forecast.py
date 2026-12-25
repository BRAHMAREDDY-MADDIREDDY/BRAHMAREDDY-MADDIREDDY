"""Synthetic one-day-ahead retail forecasts and replenishment simulation."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import date, timedelta
import json
import math
from pathlib import Path
import random
from typing import Iterable, Sequence

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

START = date(2025, 1, 6)
SERIES = tuple((f"Store-{s+1}", f"SKU-{k+1}") for s in range(3) for k in range(4))
TRAIN_END, VALID_END, DAYS = 210, 252, 294
LAGS = (1, 7, 14, 28)
ALPHAS = (0.1, 1.0, 10.0, 100.0)
FEATURES = tuple(
    [f"lag_{k}" for k in LAGS] + ["mean_last_7", "mean_last_28", "known_promotion", "day_index"]
    + [f"weekday_{d}" for d in range(7)] + [f"series_{s}_{k}" for s, k in SERIES]
)

@dataclass(frozen=True)
class Observation:
    day: int
    store: str
    sku: str
    promo: int
    demand: int

    @property
    def series(self) -> tuple[str, str]:
        return self.store, self.sku


@dataclass(frozen=True)
class Example:
    observation: Observation
    features: tuple[float, ...]
    baseline: float


def synthetic(seed: int = 42, days: int = DAYS) -> list[Observation]:
    """Synthetic unconstrained demand; promotions known before forecast date."""
    rng = random.Random(seed)
    rows = []
    for day in range(days):
        dow = (START + timedelta(days=day)).weekday()
        for index, (store, sku) in enumerate(SERIES):
            promo = int(rng.random() < 0.16)
            base = 24 + 7 * (index % 4) + 10 * (index // 4)
            weekday = [0, -2, 1, 4, 8, 15, 11][dow]
            annual = 4 * math.sin(day * 2 * math.pi / 120)
            demand = max(0, round(base + weekday + 0.03 * day + annual + promo * (13 + index % 4 * 3) + rng.gauss(0, 4)))
            rows.append(Observation(day, store, sku, promo, demand))
    return rows


def make_examples(rows: Iterable[Observation]) -> list[Example]:
    """Construct features before appending each target: no current/future demand."""
    ordered = sorted(rows, key=lambda row: (row.series, row.day))
    histories: dict[tuple[str, str], list[int]] = {}
    last_day: dict[tuple[str, str], int] = {}
    output = []
    for row in ordered:
        if row.series not in SERIES or row.promo not in (0, 1) or row.demand < 0:
            raise ValueError(f"Invalid observation: {row}")
        if row.series in last_day and row.day != last_day[row.series] + 1:
            raise ValueError(f"Non-consecutive or duplicate day for {row.series}: {row.day}")
        h = histories.setdefault(row.series, [])
        if len(h) >= max(LAGS):
            dow = (START + timedelta(days=row.day)).weekday()
            x = tuple(float(v) for v in (
                [h[-k] for k in LAGS] + [sum(h[-7:]) / 7, sum(h[-28:]) / 28, row.promo, row.day]
                + [int(d == dow) for d in range(7)] + [int(s == row.series) for s in SERIES]
            ))
            output.append(Example(row, x, float(h[-7])))
        h.append(row.demand)
        last_day[row.series] = row.day
    return sorted(output, key=lambda e: (e.observation.day, e.observation.series))


def split(examples: Sequence[Example], train_end: int = TRAIN_END, valid_end: int = VALID_END, days: int = DAYS):
    if not 28 < train_end < valid_end < days:
        raise ValueError("Use increasing date boundaries after the 28-day warm-up.")
    train = [e for e in examples if e.observation.day < train_end]
    valid = [e for e in examples if train_end <= e.observation.day < valid_end]
    test = [e for e in examples if valid_end <= e.observation.day < days]
    if not all((train, valid, test)):
        raise ValueError("Every partition must contain records.")
    return train, valid, test


def actuals(examples: Sequence[Example]) -> list[int]:
    return [e.observation.demand for e in examples]


def fit(examples: Sequence[Example], alpha: float):
    model = make_pipeline(StandardScaler(), Ridge(alpha=alpha, solver="svd"))
    model.fit(np.array([e.features for e in examples]), np.array(actuals(examples)))
    return model


def predict(model, examples: Sequence[Example]) -> list[float]:
    return np.maximum(0, model.predict(np.array([e.features for e in examples]))).tolist()


def metrics(actual: Sequence[float], predicted: Sequence[float]) -> dict:
    if len(actual) != len(predicted) or not actual:
        raise ValueError("Actual and forecast arrays must have equal nonzero lengths.")
    if any(not math.isfinite(float(x)) or x < 0 for x in [*actual, *predicted]):
        raise ValueError("Demand and forecasts must be finite and nonnegative.")
    errors = [p - a for a, p in zip(actual, predicted)]
    denominator = sum(actual)
    return {
        "n": len(actual),
        "mae_units": sum(abs(e) for e in errors) / len(actual),
        "wape": sum(abs(e) for e in errors) / denominator if denominator else None,
        "bias_ratio": sum(errors) / denominator if denominator else None,
    }


def safety_margin(actual: Sequence[int], predicted: Sequence[float], quantile: float = 0.9) -> float:
    """One-sided empirical margin from held-out validation residuals only."""
    if not 0 < quantile < 1:
        raise ValueError("Quantile must be between zero and one.")
    metrics(actual, predicted)  # shape and value validation
    return max(0.0, float(np.quantile(np.array(actual) - np.array(predicted), quantile)))


def replenish(examples: Sequence[Example], predictions: Sequence[float], margin: float, start_stock: int = 0) -> dict:
    """One-day lead time; order-up-to at t-1, arrivals before day t demand."""
    metrics(actuals(examples), predictions)
    if start_stock < 0 or margin < 0 or not math.isfinite(margin):
        raise ValueError("Stock and margin must be nonnegative and finite.")
    ordered = sorted(zip(examples, predictions), key=lambda ep: (ep[0].observation.day, ep[0].observation.series))
    stock: dict[tuple[str, str], int] = {}
    total_demand = sold = lost = order_total = ending_sum = stockout_days = 0
    for example, forecast in ordered:
        row = example.observation
        opening = stock.get(row.series, start_stock)
        target = math.ceil(forecast + margin)
        order = max(0, target - opening)
        available = opening + order
        sales = min(available, row.demand)
        lost_units = row.demand - sales
        end = available - sales
        assert sales + end == opening + order
        stock[row.series] = end
        total_demand += row.demand
        sold += sales
        lost += lost_units
        order_total += order
        ending_sum += end
        stockout_days += int(lost_units > 0)
    assert total_demand == sold + lost
    assert start_stock * len(stock) + order_total == sold + sum(stock.values())
    return {
        "demand_units": total_demand,
        "sold_units": sold,
        "lost_units": lost,
        "fill_rate": sold / total_demand if total_demand else None,
        "stockout_series_days": stockout_days,
        "mean_end_stock_units": ending_sum / len(ordered),
        "ordered_units": order_total,
        "final_stock_units": sum(stock.values()),
        "validation_margin_units": margin,
    }


def evaluate(seed: int = 42):
    raw = synthetic(seed)
    train, valid, test = split(make_examples(raw))
    val_actual, test_actual = actuals(valid), actuals(test)
    choices = []
    for alpha in ALPHAS:
        fitted = fit(train, alpha)
        pred = predict(fitted, valid)
        score = metrics(val_actual, pred)["wape"]
        choices.append((score, alpha, pred))
    _, alpha, model_val = min(choices, key=lambda t: (t[0], t[1]))
    model = fit(train + valid, alpha)
    model_test = predict(model, test)
    base_val = [e.baseline for e in valid]
    base_test = [e.baseline for e in test]
    series_scores = {}
    for series in SERIES:
        ix = [i for i, e in enumerate(test) if e.observation.series == series]
        series_scores["/".join(series)] = {
            "seasonal_naive": metrics([test_actual[i] for i in ix], [base_test[i] for i in ix]),
            "ridge": metrics([test_actual[i] for i in ix], [model_test[i] for i in ix]),
        }
    report = {
        "scope": "Synthetic demonstration, one-day-ahead rolling forecasts; not real retailer performance",
        "seed": seed,
        "partitions": {
            name: {"n": len(group), "first_day": group[0].observation.day, "last_day": group[-1].observation.day}
            for name, group in (("train", train), ("validation", valid), ("test", test))
        },
        "ridge_alpha": alpha,
        "validation": {"seasonal_naive": metrics(val_actual, base_val), "ridge": metrics(val_actual, model_val)},
        "test": {"seasonal_naive": metrics(test_actual, base_test), "ridge": metrics(test_actual, model_test)},
        "inventory": {
            "seasonal_naive": replenish(test, base_test, safety_margin(val_actual, base_val)),
            "ridge": replenish(test, model_test, safety_margin(val_actual, model_val)),
        },
        "test_by_series": series_scores,
    }
    return raw, test, base_test, model_test, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("output"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw, test, base, ridge, report = evaluate(args.seed)
    with (args.out / "synthetic_demand.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "store", "sku", "known_promotion", "demand"])
        for row in raw:
            writer.writerow([(START + timedelta(days=row.day)).isoformat(), row.store, row.sku, row.promo, row.demand])
    with (args.out / "test_forecasts.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "store", "sku", "actual_demand", "seasonal_naive", "ridge"])
        for example, b, r in zip(test, base, ridge):
            row = example.observation
            writer.writerow([(START + timedelta(days=row.day)).isoformat(), row.store, row.sku, row.demand, round(b, 6), round(r, 6)])
    (args.out / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"test": report["test"], "inventory": report["inventory"]}, indent=2))


if __name__ == "__main__":
    main()
