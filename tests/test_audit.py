import tempfile
import unittest
from pathlib import Path

from molverdict import audit
from molverdict.report import render


class Forensics(unittest.TestCase):
    def run_csv(self, text, **opts):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.csv"
            path.write_text(text, encoding="utf-8-sig")
            before = path.read_bytes()
            result = audit(path, **opts)
            self.assertEqual(before, path.read_bytes())
            return result

    def test_duplicates(self):
        r = self.run_csv("SMILES,Y\nC,1\nC,1\nC,2")
        self.assertEqual(r["findings"][-1]["records"], [1, 3])
        self.assertEqual(r["finding_counts"]["exact_duplicate"], 1)

    def test_exact_only(self):
        r = self.run_csv("SMILES,Y\nC,1\nC,1")
        self.assertEqual(r["finding_counts"], {"exact_duplicate": 1})

    def test_threshold(self):
        r = self.run_csv("SMILES,LogS,SD\nC,1,0.5\nC,1.5,0.6")
        self.assertEqual(
            r["finding_counts"], {"repeated_identity": 1, "high_reported_sd": 1}
        )

    def test_quality(self):
        r = self.run_csv("SMILES,Y,Occurrences,SD\nC,inf,2,\n,-1,1,1\nCC,,0,-2")
        for code in (
            "invalid_logs",
            "missing_logs",
            "missing_identity",
            "invalid_sd",
            "invalid_count",
            "sd_count_mismatch",
            "missing_repeat_sd",
        ):
            self.assertIn(code, r["finding_counts"])

    def test_schema(self):
        for text in ("", "SMILES,Y", "SMILES,Y,LogS\nC,1,1", "SMILES,Y,y\nC,1,1"):
            with self.assertRaises(ValueError):
                self.run_csv(text)

    def test_bad_limit(self):
        with self.assertRaises(ValueError):
            self.run_csv("SMILES,Y\nC,1", threshold=float("nan"))

    def test_escape_and_width(self):
        r = self.run_csv("SMILES,Y,Source\nC,1,<script>\nCC")
        self.assertIn("<td>&lt;script&gt;</td>", render(r))
        self.assertEqual(r["finding_counts"], {"wrong_field_count": 1})

    def test_identity(self):
        r = self.run_csv("InChIKey,SMILES,Y\nbad,C,0", key="InChIKey")
        self.assertEqual(r["distinct_keys"], 0)
        self.assertIn("invalid_inchikey_format", r["finding_counts"])
