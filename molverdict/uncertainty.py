"""Offline uncertainty audit. The viewer shows seed zero and split-level summaries."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from rdkit import rdBase

from .benchmark import FEATURES, dataset
from .conformal import evaluate, partition, quantile, ridge_geometry, selective
from .dashboard import dashboard
from .validation import validate


def summarize(rows):
    cover = [r["coverage"] for r in rows]
    return dict(
        **{
            k: float(np.mean([r[k] for r in rows]))
            for k in ("coverage", "score", "width")
        },
        limits=[min(cover), max(cover)],
        splits=len(rows),
    )


def analyze(raw):
    x, y, g, excluded = dataset(raw)
    skip = set(excluded)
    records = [
        (i, r.get("Group") or "Unknown")
        for i, r in enumerate(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))), 1)
        if i not in skip
    ]
    ids, labels = map(np.asarray, zip(*records))
    out = dict(
        sha256=hashlib.sha256(raw).hexdigest(),
        rdkit=rdBase.rdkitVersion,
        numpy=np.__version__,
        features=FEATURES,
        n=len(y),
        excluded=excluded,
        protocols={},
    )
    for name in ("random", "scaffold"):
        runs = []
        protocol = out["protocols"][name] = dict(runs=runs)
        for seed in range(30):
            fit, cal, test = partition(g, seed, name == "scaffold")
            pred, scale = ridge_geometry(x, y, fit)
            err = np.abs(y - pred)
            row = dict(
                seed=seed,
                fit=int(fit.sum()),
                cal=int(cal.sum()),
                test=int(test.sum()),
                risk=selective(err[test], scale[test]),
                results={},
            )
            runs.append(row)
            if seed == 0:
                protocol["points"] = [
                    [int(i), str(l), float(a), float(b), float(s)]
                    for i, l, a, b, s in zip(
                        ids[test], labels[test], y[test], pred[test], scale[test]
                    )
                ]
            for method, s in [("constant", np.ones(len(y))), ("scaled", scale)]:
                scores = err[cal] / s[cal]
                for pct in (80, 90, 95):
                    level = pct / 100
                    q = quantile(scores, level)
                    radius = q * s
                    by_group = {}
                    for label in np.unique(labels[test]):
                        mask = test & (labels == label)
                        by_group[str(label)] = evaluate(err[mask], radius[mask], level)
                    row["results"][method + str(pct)] = dict(
                        q=q, groups=by_group, **evaluate(err[test], radius[test], level)
                    )
        protocol["summary"] = {}
        for key in runs[0]["results"]:
            results = [t["results"][key] for t in runs]
            groups = {
                str(label): summarize(
                    [r["groups"][label] for r in results if label in r["groups"]]
                )
                for label in np.unique(labels)
                if any(label in r["groups"] for r in results)
            }
            protocol["summary"][key] = dict(groups=groups, **summarize(results))
        protocol["risk"] = [
            {
                key: float(np.mean([r["risk"][i][key] for r in runs]))
                for key in ("retained", "mae")
            }
            for i in range(4)
        ]
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raw = args.csv.read_bytes()
    report = analyze(raw)
    base = validate(raw)
    args.out.mkdir(exist_ok=True, parents=True)
    for name, text in [
        ("uncertainty.json", json.dumps(report, allow_nan=False)),
        ("dashboard.html", dashboard(raw, base, report)),
    ]:
        with (args.out / name).open("x", encoding="utf8") as file:
            file.write(text)
