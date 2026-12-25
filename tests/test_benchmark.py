import unittest

import numpy as np

from molverdict.benchmark import errors, split
from molverdict.reliability import concordance, paired, stability


class Benchmark(unittest.TestCase):
    def test_scaffold_disjoint(self):
        g = np.repeat(np.arange(20), 3)
        mask = split(g, 9, True)
        self.assertFalse(set(g[mask]) & set(g[~mask]))
        np.testing.assert_array_equal(mask, split(g, 9, True))

    def test_train_only(self):
        x = np.arange(60.0).reshape(20, 3)
        y = np.arange(20.0)
        mask = np.arange(20) >= 16
        before = errors(x, y, mask)
        x[-1] += 5000
        np.testing.assert_allclose(before[:, :-1], errors(x, y, mask)[:, :-1])

    def test_reversal(self):
        self.assertEqual(concordance([1, 2, 3], [3, 2, 1]), (-1.0, -1.0))
        self.assertEqual(concordance([1, 1], [1, 2]), (None, None))
        s = stability([{"m": [1, 2]}, {"m": [2, 1]}, {"m": [1, 3]}], "m")
        self.assertEqual(s["different_winners"], 2)

    def test_null(self):
        s = paired(np.zeros(10), 123)
        self.assertEqual(s["p"], 1.0)
        self.assertEqual(s["ci95"], [0.0, 0.0])
        self.assertIsNone(s["dz"])
