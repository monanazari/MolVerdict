import unittest

from ci.check import Drift, compare


class RegressionGate(unittest.TestCase):
    def test_roundoff(self):
        compare({"coverage": [0.7508]}, {"coverage": [0.75080000001]})

    def test_reject_drift(self):
        for bad in (0.7608, float("nan"), float("inf"), True, "0.7508"):
            with self.assertRaisesRegex(Drift, r"root.coverage\[0\]"):
                compare({"coverage": [0.7508]}, {"coverage": [bad]})

    def test_schema(self):
        for bad in ({}, {"n": True}, {"n": 1.0}, {"n": 1, "extra": 0}):
            with self.assertRaises(Drift):
                compare({"n": 1}, bad)
        with self.assertRaises(Drift):
            compare([1, 2], [1])

    def test_numeric_ties(self):
        from molverdict.conformal import selective
        import numpy as np

        scores = np.array([1.0, 2.0, 2.0 + 2e-15, 2.0 + 1e-9])
        row = selective(np.arange(4.0), scores)[1]
        self.assertEqual(row["retained"], 0.75)
        self.assertEqual(row["mae"], 1.0)
