"""Repeated cross-fitted coverage audit for the pinned AqSolDB snapshot."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from rdkit import rdBase

from .benchmark import dataset
from .conformal import partition, quantile, ridge_geometry
from .dashboard import dashboard
from .diagnostics import bh, binomial, power, wilson
from .resampling import bootstrap
from .uncertainty import analyze
from .validation import validate


def folds(groups, seed, grouped):
    units = groups if grouped else np.arange(len(groups))
    blocks = np.array_split(
        np.random.default_rng(seed).permutation(np.unique(units)), 5
    )
    masks = [np.isin(units, b) for b in blocks]
    for i, test in enumerate(masks):
        cal = masks[(i + 1) % 5]
        yield ~(cal | test), cal, test


def intervals(x, y, fit, cal, test):
    predicted, scale = ridge_geometry(x, y, fit)
    error = abs(predicted - y)
    for name, s in [("constant", np.ones_like(scale)), ("scaled", scale)]:
        scores = error[cal] / s[cal]
        for level in (80, 90, 95):
            radius = quantile(scores, level / 100) * s[test]
            yield name + str(level), error[test] <= radius, 2 * radius


def reference(x, y, g, labels):
    masks = partition(g, 120, False)
    covered = next(h for key, h, _ in intervals(x, y, *masks) if key == "scaled90")
    result = {}
    for label in np.unique(labels):
        a = covered[labels[masks[2]] == label]
        n = len(a)
        k = int(a.sum())
        if n:
            result[str(label)] = dict(
                n=n, k=k, wilson=wilson(k, n), p=binomial(k, n, 0.9), power=power(n)
            )
    for row, q in zip(result.values(), bh([r["p"] for r in result.values()])):
        row["adjusted"] = q
    return result


def summarize(hits, widths, labels):
    result = {}
    for label in np.unique(labels):
        mask = labels == label
        by_row = hits[:, mask].mean(0)
        by_run = hits[:, mask].mean(1)
        result[str(label)] = dict(
            n=len(by_row),
            coverage=float(by_row.mean()),
            repeat=by_run.tolist(),
            width=float(widths[:, mask].mean()),
        )
    return result


def sensitivity(hits, labels, g, empty):
    mask = labels == "G4"
    rates = hits.mean(0)
    scores = rates[mask]
    groups = g[mask]
    ids, n = np.unique(groups, return_counts=True)
    keep = groups != ids[n.argmax()]
    omitted = [
        float(scores[groups != key].mean()) for key in ids if key != ids[n.argmax()]
    ]
    rng = np.random.default_rng(610)
    other = rates[~mask]
    matched = [
        rng.choice(other, len(scores), replace=False).mean() for _ in range(5000)
    ]
    return dict(
        scaffolds=len(ids),
        largest=int(n.max()),
        largest_is_empty=bool(empty[mask][~keep].all()),
        largest_coverage=float(scores[~keep].mean()),
        other_omissions=[min(omitted), max(omitted)],
        without_largest=float(scores[keep].mean()),
        cluster_range=bootstrap(scores, groups, 5000, 610),
        other=float(other.mean()),
        matched_range=np.percentile(matched, [2.5, 97.5]).tolist(),
        always_missed=int((scores == 0).sum()),
        always_covered=int((scores == 1).sum()),
    )


def study(raw):
    x, y, g, excluded, empty = dataset(raw, return_empty=True)
    skip = set(excluded)
    labels = np.array(
        [
            row["Group"]
            for i, row in enumerate(
                csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))), 1
            )
            if i not in skip
        ]
    )
    if set(labels) != {"G1", "G2", "G3", "G4", "G5"}:
        raise ValueError("Expected AqSolDB groups G1–G5")
    out = dict(
        sha256=hashlib.sha256(raw).hexdigest(),
        rdkit=rdBase.rdkitVersion,
        numpy=np.__version__,
        n=len(y),
        excluded=excluded,
        reference=reference(x, y, g, labels),
        protocols={},
    )
    for name in ("random", "scaffold"):
        matrices = {}
        for i in range(20):
            for fit, cal, test in folds(g, 100 + i, name == "scaffold"):
                for key, h, w in intervals(x, y, fit, cal, test):
                    if key not in matrices:
                        matrices[key] = (
                            np.empty((20, len(y)), bool),
                            np.empty((20, len(y))),
                        )
                    hits, widths = matrices[key]
                    hits[i, test] = h
                    widths[i, test] = w
        out["protocols"][name] = dict(
            summary={key: summarize(*pair, labels) for key, pair in matrices.items()},
            sensitivity=sensitivity(matrices["scaled90"][0], labels, g, empty),
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raw = args.csv.read_bytes()
    report = study(raw)
    args.out.mkdir(exist_ok=True, parents=True)
    with (args.out / "subgroup.json").open("x", encoding="utf8") as file:
        json.dump(report, file, indent=2, allow_nan=False)
    uncertainty = analyze(raw)
    uncertainty["subgroup"] = report
    html = dashboard(raw, validate(raw), uncertainty)
    with (args.out / "dashboard.html").open("x", encoding="utf8") as file:
        file.write(html)
