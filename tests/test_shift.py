import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from molverdict.drift import distances, domain_auc
from molverdict.shift import compare, publish


class ShiftTests(unittest.TestCase):
    def test_distance(self):
        a = np.arange(10)
        self.assertAlmostEqual(distances(a, a + 2)["w1"], 2)
        self.assertEqual(distances(a, a)["psi"], 0)
        self.assertIsNone(distances(np.ones(5), a)["standardized"])

    def test_domains(self):
        x = np.ones((30, 2))
        self.assertEqual(domain_auc(x, x), .5)
        self.assertEqual(domain_auc(x, x * 2), 1.)

    def test_decomposition_and_export(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(200, 8))
        y = x[:, 0] + rng.normal(size=200)
        report, points = compare(x, y, np.arange(len(y)), {"Other": (x, y + 3)})
        for r in report.values():
            for m in (r["all"], r["quarter"]):
                self.assertAlmostEqual(m["mae"], m["over"] + m["under"])
            self.assertAlmostEqual(sum(r["prediction_terms"].values()),
                                   r["quarter"]["prediction"] - r["all"]["prediction"])
        with TemporaryDirectory() as folder:
            publish(folder, report, points)
            html = Path(folder, "index.html").read_text(encoding="utf8")
            self.assertNotIn("__ENGINE__", html)
            self.assertIn("THREE.Scene", html)

    def test_reference_replay(self):
        root = Path(__file__).resolve().parents[1] / "results"
        old = json.loads((root / "external-v08.json").read_text())["results"]
        new = json.loads((root / "shift-v09.json").read_text())
        for k, r in new.items():
            baseline = old["Internal" if k == "AqSolDB" else k]["mean"]
            self.assertAlmostEqual(r["gap"], baseline["mae_25"] - baseline["mae_100"])
        self.assertLess(new["Biogen"]["crossfit_offset_gap"], 0)
        self.assertEqual(new["Biogen"]["positive_runs"], 30)
