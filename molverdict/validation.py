"""Reproduce the v0.5 design and run the fixed AqSolDB validation protocol."""

import argparse
import json
from pathlib import Path
import numpy as np
from .benchmark import dataset, errors, experiments, split
from .dashboard import dashboard
from .resampling import agreement, dependence, matched


def interval(x):
    return [float(np.mean(x)), *np.percentile(x, [2.5, 97.5]).tolist()]


def validate(raw):
    base = experiments(raw)
    x, y, g, _, empty = dataset(raw, return_empty=True)
    results = dict(
        size=800,
        repeats=100,
        draws=5000,
        rows=[],
        metrics={},
        empty_count=int(empty.sum()),
    )
    trials = [t for t in base["trials"] if t["protocol"] == "scaffold"]
    blocks = []
    for t in trials:
        seed = t["seed"]
        test = split(g, seed, True)
        e = errors(x, y, test)
        if seed == 0:
            results["paired"] = dependence(e[1] - e[3], g[test])
        sub = matched(e, seed)
        blocks.append(sub)
        row = dict(seed=seed, n=t["n"], empty=int(empty[test].sum()))
        for metric, draws in sub.items():
            full = np.array(t[metric])
            winner = draws == draws.min(axis=1, keepdims=True)
            row[metric] = dict(
                full=t[metric],
                matched=[interval(c) for c in draws.T],
                flip=float(np.any(winner != (full == full.min()), axis=1).mean()),
            )
        results["rows"].append(row)
    for m in ["mae", "rmse"]:
        a = np.stack([b[m] for b in blocks], axis=1)
        full = np.array([t[m] for t in trials])[None, :, :]
        no_empty = [r["seed"] for r in results["rows"] if not r["empty"]]

        def stats(z):
            return {k: interval(v) for k, v in agreement(z).items()}

        results["metrics"][m] = dict(
            original=stats(full),
            matched=stats(a),
            excluding_empty_test=stats(full[:, no_empty]),
            retained=len(no_empty),
        )
    base["validation"] = results
    return base


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raw = args.csv.read_bytes()
    report = validate(raw)
    args.out.mkdir(exist_ok=True, parents=True)
    for name, text in [
        ("validation.json", json.dumps(report, indent=2, allow_nan=False)),
        ("dashboard.html", dashboard(raw, report)),
    ]:
        with (args.out / name).open("x", encoding="utf8") as f:
            f.write(text)
