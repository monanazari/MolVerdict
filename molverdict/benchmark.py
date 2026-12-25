"""Fixed-design solubility baseline audit. No tuning on evaluation data."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from rdkit import Chem, rdBase
from rdkit.Chem.Scaffolds import MurckoScaffold

from .dashboard import dashboard
from .reliability import paired, stability

FEATURES = [
    "MolWt",
    "MolLogP",
    "TPSA",
    "NumHDonors",
    "NumHAcceptors",
    "NumRotatableBonds",
    "RingCount",
    "HeavyAtomCount",
]
ALPHAS = (1, 100, 1000)
MODELS = ["Mean"] + [f"Ridge {a}" for a in ALPHAS]


def dataset(raw, *, return_empty=False):
    data, groups, excluded = [], [], []
    with rdBase.BlockLogs():
        for i, row in enumerate(
            csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))), 1
        ):
            mol = Chem.MolFromSmiles(row["SMILES"])
            try:
                values = [float(row[k]) for k in FEATURES + ["Solubility"]]
            except (TypeError, ValueError):
                values = []
            if not mol or not values or not np.isfinite(values).all():
                excluded.append(i)
                continue
            groups.append(MurckoScaffold.MurckoScaffoldSmiles(mol=mol))
            data.append(values)
    a = np.array(data)
    names, codes = np.unique(groups, return_inverse=True)
    result = a[:, :-1], a[:, -1], codes.ravel(), excluded
    if return_empty:
        return (*result, names[codes.ravel()] == "")
    return result


def split(groups, seed, grouped):
    rng = np.random.default_rng(seed)
    units = groups if grouped else np.arange(len(groups))
    order = rng.permutation(np.unique(units))
    return np.isin(units, order[: max(1, len(order) // 5)])


def errors(x, y, test):
    train = ~test
    mean = y[train].mean()
    scale = x[train].std(axis=0)
    z = (x - x[train].mean(axis=0)) / np.where(scale > 0, scale, 1)
    a = z[train]
    predictions = [np.full(test.sum(), mean)]
    for alpha in ALPHAS:
        coef = np.linalg.solve(
            a.T @ a + alpha * np.eye(a.shape[1]), a.T @ (y[train] - mean)
        )
        predictions.append(mean + z[test] @ coef)
    return np.abs(np.asarray(predictions) - y[test])


def experiments(raw, runs=30):
    x, y, groups, excluded = dataset(raw)
    result = dict(
        sha256=hashlib.sha256(raw).hexdigest(),
        rdkit=rdBase.rdkitVersion,
        numpy=np.__version__,
        features=FEATURES,
        models=MODELS,
        n=len(y),
        excluded=excluded,
        scaffolds=len(np.unique(groups)),
        largest_group=int(np.bincount(groups).max()),
        trials=[],
    )
    for protocol in ("random", "scaffold"):
        for seed in range(runs):
            test = split(groups, seed, protocol == "scaffold")
            e = errors(x, y, test)
            if protocol == "random" and seed == 0:
                result["paired"] = paired(e[1] - e[3])
            result["trials"].append(
                dict(
                    protocol=protocol,
                    seed=seed,
                    n=int(test.sum()),
                    mae=e.mean(axis=1).tolist(),
                    rmse=np.sqrt((e**2).mean(axis=1)).tolist(),
                )
            )
    result["summary"] = {
        p: {
            m: stability([t for t in result["trials"] if t["protocol"] == p], m)
            for m in ("mae", "rmse")
        }
        for p in ("random", "scaffold")
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raw = args.csv.read_bytes()
    report = experiments(raw)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "benchmark.json").open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2, allow_nan=False)
    with (args.out / "dashboard.html").open("x", encoding="utf-8") as file:
        file.write(dashboard(raw, report))
