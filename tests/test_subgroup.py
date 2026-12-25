import unittest

import numpy as np

from molverdict.diagnostics import bh, binomial, power, wilson
from molverdict.subgroup import folds, intervals


class Subgroups(unittest.TestCase):
    def test_exact_tail(self):
        self.assertAlmostEqual(binomial(1, 3, 0.5), 0.5)
        self.assertEqual(binomial(-1, 4, 0.9), 0)
        self.assertAlmostEqual(power(32), 0.627893062335)

    def test_wilson(self):
        lo, hi = wilson(0, 10)
        self.assertAlmostEqual(lo, 0)
        self.assertAlmostEqual(hi, 0.27753279986)
        with self.assertRaises(ValueError):
            wilson(3, 2)

    def test_bh_order(self):
        np.testing.assert_allclose(
            bh([0.04, 0.01, 0.03, 0.5]), [0.053333333, 0.04, 0.053333333, 0.5]
        )

    def test_once_and_disjoint(self):
        groups = np.repeat(np.arange(20), np.arange(1, 21))
        for grouped in (False, True):
            masks = list(folds(groups, 100, grouped))
            for j in (1, 2):
                np.testing.assert_array_equal(
                    np.sum([m[j] for m in masks], axis=0), np.ones(len(groups))
                )
            for fit, cal, test in masks:
                self.assertFalse(np.any((cal & test) | (fit & cal) | (fit & test)))
                if grouped:
                    self.assertFalse(set(groups[test]) & set(groups[fit | cal]))

    def test_test_label_isolation(self):
        rng = np.random.default_rng(4)
        x = rng.normal(size=(150, 3))
        y = rng.normal(size=150)
        masks = next(folds(np.arange(150), 100, False))
        widths = [w for _, _, w in intervals(x, y, *masks)]
        y[masks[2]] += 999
        np.testing.assert_allclose(widths, [w for _, _, w in intervals(x, y, *masks)])
