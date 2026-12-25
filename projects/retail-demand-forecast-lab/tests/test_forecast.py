from dataclasses import replace
import math
import unittest

from forecast import (
    FEATURES, SERIES, TRAIN_END, VALID_END, DAYS, actuals, evaluate, fit,
    make_examples, metrics, predict, replenish, safety_margin, split, synthetic
)


class ForecastTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = synthetic()
        cls.examples = make_examples(cls.raw)
        cls.train, cls.valid, cls.test = split(cls.examples)
        cls.result = evaluate()

    def test_seed_reproducibility(self):
        self.assertEqual(self.raw, synthetic())
        self.assertNotEqual(self.raw, synthetic(43))

    def test_row_grain(self):
        self.assertEqual(len(self.raw), DAYS * len(SERIES))
        self.assertEqual(len({(r.day, r.series) for r in self.raw}), len(self.raw))

    def test_partition_order(self):
        self.assertEqual(self.train[-1].observation.day, TRAIN_END - 1)
        self.assertEqual(self.valid[0].observation.day, TRAIN_END)
        self.assertEqual(self.valid[-1].observation.day, VALID_END - 1)
        self.assertEqual(self.test[0].observation.day, VALID_END)
        self.assertEqual(self.test[-1].observation.day, DAYS - 1)
        self.assertEqual(len(self.test), (DAYS - VALID_END) * len(SERIES))

    def test_features_use_previous_observations(self):
        e = self.examples[0]
        r = e.observation
        history = {a.day: a.demand for a in self.raw if a.series == r.series}
        self.assertEqual(e.features[0], history[r.day - 1])
        self.assertEqual(e.baseline, history[r.day - 7])
        self.assertEqual(e.features[4], sum(history[d] for d in range(r.day - 7, r.day))/7)
        self.assertEqual(len(e.features), len(FEATURES))

    def test_current_and_future_target_changes_do_not_leak(self):
        original = self.test[0]
        day, series = original.observation.day, original.observation.series
        changed = [replace(r, demand=r.demand + 1000) if r.day >= day and r.series == series else r for r in self.raw]
        altered = next(e for e in make_examples(changed) if e.observation.day == day and e.observation.series == series)
        self.assertEqual(original.features, altered.features)
        self.assertEqual(original.baseline, altered.baseline)
        self.assertNotEqual(original.observation.demand, altered.observation.demand)
        model = fit(self.train, 1.0)
        self.assertAlmostEqual(predict(model, [original])[0], predict(model, [altered])[0])

    def test_no_cross_series_leakage(self):
        changed = [replace(r, demand=r.demand + 1000) if r.series == SERIES[0] else r for r in self.raw]
        original_other = [e.features for e in self.examples if e.observation.series != SERIES[0]]
        changed_other = [e.features for e in make_examples(changed) if e.observation.series != SERIES[0]]
        self.assertEqual(original_other, changed_other)

    def test_duplicate_and_gap_rejected(self):
        with self.assertRaises(ValueError):
            make_examples(self.raw + [self.raw[0]])
        with self.assertRaises(ValueError):
            make_examples([row for row in self.raw if not (row.day == 50 and row.series == SERIES[0])])

    def test_metric_known_values(self):
        result = metrics([10, 20], [8, 25])
        self.assertAlmostEqual(result["mae_units"], 3.5)
        self.assertAlmostEqual(result["wape"], 7/30)
        self.assertAlmostEqual(result["bias_ratio"], 3/30)

    def test_zero_denominator(self):
        r = metrics([0, 0], [1, 2])
        self.assertIsNone(r["wape"])
        self.assertIsNone(r["bias_ratio"])
        self.assertEqual(r["mae_units"], 1.5)

    def test_bad_metric_input(self):
        for a,p in (([],[]),([1],[1,2]),([1],[-1]),([1],[float("nan")])):
            with self.assertRaises(ValueError):
                metrics(a,p)

    def test_safety_margin_calibrates_underforecast(self):
        self.assertGreaterEqual(safety_margin([10, 10], [8, 12]), 0)
        self.assertEqual(safety_margin([10, 10], [15, 20]), 0)

    def test_replenishment_conservation(self):
        predictions = [e.baseline for e in self.test]
        result = replenish(self.test, predictions, 3.0, start_stock=2)
        self.assertEqual(result["demand_units"], result["sold_units"] + result["lost_units"])
        self.assertEqual(2*len(SERIES) + result["ordered_units"], result["sold_units"] + result["final_stock_units"])
        self.assertGreaterEqual(result["fill_rate"], 0)
        self.assertLessEqual(result["fill_rate"], 1)

    def test_full_evaluation(self):
        _, test, baseline, ridge, report = self.result
        self.assertEqual(len(test), len(baseline))
        self.assertEqual(len(test), len(ridge))
        self.assertEqual(len(report["test_by_series"]), len(SERIES))
        self.assertTrue(all(math.isfinite(x) and x >= 0 for x in ridge))
        self.assertIn(report["ridge_alpha"], (0.1, 1.0, 10.0, 100.0))
        self.assertEqual(report["test"]["ridge"]["n"], len(test))

    def test_known_promotion_feature_is_not_target_leakage(self):
        target = self.test[0]
        observation = target.observation
        changed = [replace(r, promo=1-r.promo) if (r.day, r.series) == (observation.day, observation.series) else r for r in self.raw]
        altered = next(e for e in make_examples(changed) if e.observation.day == observation.day and e.observation.series == observation.series)
        differing = [name for name, old, new in zip(FEATURES, target.features, altered.features) if old != new]
        self.assertEqual(differing, ["known_promotion"])
        self.assertEqual(target.observation.demand, altered.observation.demand)
        self.assertEqual(target.baseline, altered.baseline)


if __name__ == "__main__":
    unittest.main()
