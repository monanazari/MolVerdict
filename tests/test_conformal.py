import unittest

import numpy as np

from molverdict.conformal import (
    evaluate,
    partition,
    quantile,
    ridge_geometry,
    selective,
)


class Conformal(unittest.TestCase):
    def test_group_disjointness(self):
        groups = np.repeat(np.arange(20), 3)
        fit, cal, test = partition(groups, 2, True)
        np.testing.assert_array_equal(
            sum([fit.astype(int), cal, test]), np.ones(len(groups))
        )
        self.assertFalse(set(groups[cal]) & set(groups[fit]))
        self.assertFalse(set(groups[test]) & set(groups[fit | cal]))

    def test_order_statistic(self):
        self.assertEqual(quantile(np.arange(1, 21), 0.90), 19)
        self.assertEqual(quantile(np.ones(19), 0.95), 1)
        for scores in ([1, 2], [-1] * 30, [np.nan] * 30):
            with self.assertRaises(ValueError):
                quantile(scores, 0.95)

    def test_holdout_labels(self):
        x = np.arange(100.0).reshape(50, 2)
        y = np.arange(50.0)
        fit, cal, test = partition(np.arange(50), 3, False)
        before = ridge_geometry(x, y, fit)
        y[test | cal] += 1000
        np.testing.assert_allclose(before, ridge_geometry(x, y, fit))

    def test_score_and_boundary(self):
        r = evaluate(np.array([1.0, 2.0]), np.ones(2), 0.8)
        self.assertEqual(r["coverage"], 0.5)
        self.assertAlmostEqual(r["score"], 7.0)

    def test_retention_ties(self):
        r = selective(np.arange(4.0), np.ones(4))
        self.assertEqual(r[0]["retained"], 1.0)
        self.assertEqual(r[0]["mae"], 1.5)

    def test_nested(self):
        scores = np.random.default_rng(42).random(200)
        q = [quantile(scores, k) for k in (0.8, 0.9, 0.95)]
        self.assertEqual(q, sorted(q))
