import unittest

import numpy as np

from molverdict.reliability import stability
from molverdict.resampling import agreement, bootstrap, matched


class Validation(unittest.TestCase):
    def test_group_sampling_preserves_rows_and_weights(self):
        delta = np.array([0.0, 0.0, 0.0, 4.0, 7.0, 7.0])
        groups = np.array([0, 0, 0, 1, 2, 2])
        rng = np.random.default_rng(510)
        reference = []
        for sample in rng.integers(3, size=(1000, 3)):
            reference.append(
                np.concatenate([delta[groups == g] for g in sample]).mean()
            )
        np.testing.assert_allclose(
            bootstrap(delta, groups, 1000), np.percentile(reference, [2.5, 97.5])
        )

    def test_shared_rows(self):
        x = np.arange(20.0)
        e = np.stack([x, x + 2])
        draws = matched(e, 3, 10, 5)
        np.testing.assert_allclose(draws["mae"][:, 1] - draws["mae"][:, 0], 2.0)
        np.testing.assert_array_equal(draws["rmse"], matched(e, 3, 10, 5)["rmse"])

    def test_full_size(self):
        e = np.arange(20.0).reshape(2, 10)
        result = matched(e, 1, 10, 1)
        np.testing.assert_allclose(result["mae"][0], e.mean(1))
        np.testing.assert_allclose(result["rmse"][0], np.sqrt((e**2).mean(1)))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            matched(np.zeros((2, 10)), 0, 11)
        with self.assertRaises(ValueError):
            bootstrap([1.0, 2.0], [0, 0])

    def test_rank_ties_against_reference(self):
        a = np.array([[1.0, 1.0, 3.0, 4.0], [1.0, 2.0, 3.0, 4.0], [4.0, 3.0, 1.0, 2.0]])
        s = stability([{"m": row} for row in a], "m")
        result = agreement(a[None, :, :])
        for k in ("tau_b", "spearman"):
            self.assertAlmostEqual(result[k][0], s[k])
        self.assertAlmostEqual(
            result["disagreement"][0], s["different_winners"] / s["pairs"]
        )
