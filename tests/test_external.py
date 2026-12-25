import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from molverdict.cohorts import cohorts, log_s, verified
from molverdict.external import trial


class ExternalTests(unittest.TestCase):
    def test_units(self):
        self.assertAlmostEqual(log_s({"KSOL": "100"}, 200), -4)
        self.assertAlmostEqual(log_s({"log solubility": "1"}, 100), -4)
        for value in ("0", "-1", "nan"):
            with self.assertRaises(ValueError):
                log_s({"KSOL": value}, 100)

    def test_digest(self):
        with TemporaryDirectory() as folder:
            Path(folder, "aq.csv").write_bytes(b"modified")
            with self.assertRaises(ValueError):
                verified(folder, "aq.csv")

    def test_disjoint(self):
        data = cohorts(
            b"SMILES,InChIKey\nCCO,unused\n",
            b"SMILES,log solubility\nCCO.[Na+],1\nCCCC,1\nCCN,1\nNCC,2\n",
            b"SMILES,KSOL\nCCCC,1\nCCCO,10\nCC,0\n",
        )
        self.assertEqual(data["Biogen"][2], dict(rows=4, collapsed=1, unique=3,
                         rejected=0, aq_overlap=1, other_overlap=1, retained=1))
        self.assertEqual(data["ASAP"][2]["rejected"], 1)
        self.assertEqual(data["ASAP"][1].tolist(), [-5])

    def test_external_labels_cannot_change_training_or_calibration(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(200, 8))
        y = rng.normal(size=200)

        def run(offset):
            return trial(x, y, np.arange(200), 3, {"held": (x[:20], y[:20] + offset)})

        a, b = run(0), run(1000)
        self.assertEqual(a["Internal"]["metrics"], b["Internal"]["metrics"])
        for method in ("constant", "scaled"):
            key = method + "_90_width"
            self.assertEqual(a["held"]["metrics"][key], b["held"]["metrics"][key])
        self.assertGreater(b["held"]["mae"].min(), 900)

    def test_unresolved_parent_is_quarantined(self):
        from unittest.mock import patch
        from molverdict.cohorts import collect

        with patch("molverdict.cohorts.identity", side_effect=ValueError):
            data, counts = collect(b"SMILES,KSOL\nCCC,10\n")
        self.assertFalse(data)
        self.assertEqual(counts["rejected"], 1)
