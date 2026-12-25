"""Verified inputs and disjoint external solubility cohorts."""
import csv
import hashlib
import io
import math
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors
from rdkit.Chem.MolStandardize import rdMolStandardize

from .benchmark import FEATURES

HF = "https://huggingface.co/datasets/scikit-fingerprints/"
SOURCES = {
    "aq.csv": (
        "https://raw.githubusercontent.com/mcsorkun/AqSolDB/"
        "8e02b548fd9a78778ff89a5aa9a460d1a289cc3a/results/data_curated.csv",
        "363a42a4e4ea8e6039758146d34efdd95cde2da81c665316cacc1869e0a805ed",
    ),
    "solubility.csv": (
        HF + "Biogen_ADME_Solubility_v2/resolve/76e46feca9756b6a773dc36ab0b61b3466af8bab/solubility.csv",
        "aab388f551fed815acfa8a1762321dae6dcbf9c24fcd4b74fa0be57a6a573bf7",
    ),
    "ksol.csv": (
        HF + "ASAP_OpenADMET_KSOL/resolve/f0c8163a2f3e8649192eff399d6d0103f67dd5ab/ksol.csv",
        "9b9844498782031ced1bf10f70773632e063ce81e274b90be521f3ece04126d5",
    ),
}


def verified(folder, name):
    url, digest = SOURCES[name]
    path = Path(folder) / name
    if path.exists():
        raw = path.read_bytes()
    else:
        with urlopen(url, timeout=90) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected SHA256 for {name}")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return raw


def rows(raw):
    return csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))


def identity(mol):
    parent = rdMolStandardize.FragmentParent(mol)
    key = Chem.MolToInchiKey(parent)[:14]
    if len(key) != 14:
        raise ValueError("Missing connectivity key")
    return key


def log_s(row, weight):
    if "KSOL" in row:
        value = math.log10(float(row["KSOL"])) - 6
    else:
        value = float(row["log solubility"]) - 3 - math.log10(weight)
    if not math.isfinite(value):
        raise ValueError("Non-finite endpoint")
    return value


def collect(raw):
    groups = defaultdict(list)
    rejected = total = 0
    for row in rows(raw):
        total += 1
        mol = Chem.MolFromSmiles(row["SMILES"])
        if not mol or not mol.GetNumAtoms():
            rejected += 1
            continue
        vector = [getattr(Descriptors, k)(mol) for k in FEATURES]
        try:
            target = log_s(row, vector[0])
        except ValueError:
            rejected += 1
            continue
        try:
            key = identity(mol)
        except ValueError:
            rejected += 1
            continue
        groups[key].append(vector + [target])
    return groups, dict(rows=total, rejected=rejected, unique=len(groups),
                        collapsed=total - rejected - len(groups))


def cohorts(aq, biogen, asap):
    with rdBase.BlockLogs():
        blocked = set()
        for row in rows(aq):
            blocked.add(row["InChIKey"][:14])
            mol = Chem.MolFromSmiles(row["SMILES"])
            if mol:
                blocked.add(identity(mol))
        a, b = collect(biogen), collect(asap)
    result = {}
    for name, (groups, counts), other in [
        ("Biogen", a, b[0]), ("ASAP", b, a[0])
    ]:
        remaining = groups.keys() - blocked
        keep = sorted(remaining - other.keys())
        if not keep:
            raise ValueError(f"No independent records for {name}")
        counts.update(aq_overlap=len(groups) - len(remaining),
                      other_overlap=len(remaining) - len(keep), retained=len(keep))
        data = np.array([np.median(groups[k], axis=0) for k in keep])
        result[name] = (data[:, :-1], data[:, -1], counts)
    return result
