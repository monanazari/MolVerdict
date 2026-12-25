"""Strict SMILES inspection and bounded, illustrative conformer generation."""

from rdkit import Chem, rdBase
from rdkit.Chem import AllChem


def inspect_smiles(text):
    if not text:
        return None, "missing_smiles"
    params = Chem.SmilesParserParams()
    params.parseName = False
    params.allowCXSMILES = False
    params.sanitize = False
    params.removeHs = False
    with rdBase.BlockLogs():
        mol = Chem.MolFromSmiles(text, params)
        if mol is None or not mol.GetNumAtoms():
            return None, "invalid_smiles"
        if Chem.SanitizeMol(mol, catchErrors=True):
            return None, "sanitization_failed"
        if any(a.GetAtomicNum() == 0 for a in mol.GetAtoms()):
            return None, "wildcard_atom"
        for atom in mol.GetAtoms():
            atom.SetAtomMapNum(0)
        mol = Chem.RemoveHs(mol)
        Chem.AssignStereochemistry(mol, cleanIt=True, force=True)
        return Chem.MolToSmiles(mol, isomericSmiles=True), (
            "multiple_fragments" if len(Chem.GetMolFrags(mol)) > 1 else None
        )


def preview(key):
    mol = Chem.MolFromSmiles(key)
    if mol.GetNumAtoms() > 60 or len(Chem.GetMolFrags(mol)) != 1:
        return None
    with rdBase.BlockLogs():
        try:
            mol = Chem.AddHs(mol)
            settings = AllChem.ETKDGv3()
            settings.randomSeed = 42
            settings.maxIterations = 50
            if AllChem.EmbedMolecule(mol, settings) < 0:
                return None
            return dict(
                atoms=[
                    [a.GetSymbol(), *map(float, p)]
                    for a, p in zip(mol.GetAtoms(), mol.GetConformer().GetPositions())
                ],
                bonds=[
                    [b.GetBeginAtomIdx(), b.GetEndAtomIdx()] for b in mol.GetBonds()
                ],
            )
        except (ValueError, RuntimeError):
            return None
