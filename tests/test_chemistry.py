import unittest

from molverdict.chemistry import inspect_smiles, preview


class Chemistry(unittest.TestCase):
    def test_equivalent(self):
        for a, b in [("CCO", "OCC"), ("c1ccccc1", "C1=CC=CC=C1"), ("[CH3:1]O", "CO")]:
            self.assertEqual(inspect_smiles(a), inspect_smiles(b))

    def test_distinct(self):
        for a, b in [("C[C@H](O)F", "C[C@@H](O)F"), ("[13CH4]", "C"), ("N", "[NH4+]")]:
            self.assertNotEqual(inspect_smiles(a), inspect_smiles(b))

    def test_rejections(self):
        for s in ("C1CC", "C(C)(C)(C)(C)C", "C name", "*", ""):
            self.assertIsNone(inspect_smiles(s)[0])

    def test_fragment(self):
        key, status = inspect_smiles("[Na+].[Cl-]")
        self.assertEqual(status, "multiple_fragments")
        self.assertIsNone(preview(key))

    def test_coordinates(self):
        model = preview("CCO")
        self.assertEqual(len(model["atoms"]), 9)
        self.assertEqual(len(model["bonds"]), 8)
