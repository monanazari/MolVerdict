import unittest

from molverdict.statistics import describe, summarize


class Stats(unittest.TestCase):
    def test_sample(self):
        s = describe([1, 2, 3])
        self.assertEqual((s["variance"], s["iqr"], s["mad"]), (1, 1, 1))
        self.assertIsNone(describe([1])["sd"])
        self.assertEqual(describe([]), {"n": 0})

    def test_repeats(self):
        r = summarize(
            [
                (1, 0, 1, 1, "A", 0, 1),
                (2, 1, 1, 2, "A", 0.5, 2),
                (3, None, 2, 2, "B", 0.9, 3),
            ],
            0.5,
        )
        self.assertEqual(
            (r["repeat_sd"]["n"], r["high_repeat_sd"], r["excluded"]), (2, 1, 1)
        )
        self.assertIsNone(r["predictors"]["MolWt"]["pearson"])

    def test_flags(self):
        s = summarize(
            [
                (i, x, None, None, "A", None, None)
                for i, x in enumerate([1, 2, 3, 4, 50], 1)
            ],
            0.5,
        )
        self.assertEqual(s["tukey_records"], [5])
        self.assertEqual(s["mad_records"], [5])
