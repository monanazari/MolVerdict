"""Replay v0.8 selection and diagnose changes in absolute error."""
import argparse
import json
from pathlib import Path

import numpy as np

from .benchmark import FEATURES, dataset
from .cohorts import SOURCES, verified, cohorts
from .conformal import partition, ridge_geometry
from .drift import distances, domain_auc


def profile(pred, actual, mask):
    e = pred[mask] - actual[mask]
    return np.array([abs(e).mean(), e.clip(min=0).mean(), (-e).clip(min=0).mean(),
                     pred[mask].mean(), actual[mask].mean()])


def compare(x, y, groups, external):
    history = {name: [] for name in ["AqSolDB", *external]}
    clouds = {}
    for seed in range(30):
        fit, _, test = partition(groups, seed, False)
        train = x[fit]
        for name, (v, actual) in {"AqSolDB": (x[test], y[test]), **external}.items():
            mask = np.arange(len(train) + len(v)) < len(train)
            pred, scale = ridge_geometry(np.vstack((train, v)), np.r_[y[fit], actual], mask)
            pred, scale = pred[~mask], scale[~mask]
            cut = np.sort(scale)[(len(v) - 1) // 4]
            low = scale <= cut + 1e-12
            all_rows = np.ones(len(v), bool)
            if seed == 0:
                clouds[name] = np.c_[scale, actual, pred, low].round(5).tolist()
            # Exact linear decomposition of the change in mean prediction.
            sd = np.where(train.std(0) > 0, train.std(0), 1)
            z = (train - train.mean(0)) / sd
            beta = np.linalg.solve(z.T @ z + np.eye(z.shape[1]),
                                   z.T @ (y[fit] - y[fit].mean())) / sd
            terms = (v[low].mean(0) - v.mean(0)) * beta
            middle = (actual >= np.quantile(actual, .1)) & (actual <= np.quantile(actual, .9))
            def gap(m):
                return profile(pred, actual, m & low)[0] - profile(pred, actual, m)[0]

            # Post-hoc diagnostic only. Each offset uses the opposite half.
            half = np.random.default_rng(seed).permutation(len(v)) % 2 == 0
            e = pred - actual
            adj = abs(e - np.where(half, e[~half].mean(), e[half].mean()))
            history[name].append((profile(pred, actual, all_rows),
                                  profile(pred, actual, low), terms,
                                  gap(all_rows), gap(middle), adj[low].mean() - adj.mean()))
    report = {}
    for name, runs in history.items():
        full, quarter, terms, gaps, middle, adjusted = map(np.array, zip(*runs))
        keys = ["mae", "over", "under", "prediction", "observed"]
        report[name] = dict(
            all=dict(zip(keys, full.mean(0))), quarter=dict(zip(keys, quarter.mean(0))),
            prediction_terms=dict(zip(FEATURES, terms.mean(0))),
            gap=gaps.mean(), gap_range=[gaps.min(), gaps.max()],
            positive_runs=int((gaps > 0).sum()), central80_gap=middle.mean(),
            crossfit_offset_gap=adjusted.mean())
        if name in external:
            v = external[name][0]
            report[name].update(auc=domain_auc(x, v),
                                drift={k: distances(a, b)
                                       for k, a, b in zip(FEATURES, x.T, v.T)})
    return report, clouds


def publish(folder, report, clouds):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "shift.json").write_text(json.dumps(report, indent=2, allow_nan=False)
                                        + "\n", encoding="utf8")
    here = Path(__file__).parent
    template = (here / "shift.txt").read_text(encoding="utf8")
    html = template.replace("__ENGINE__", (here / "three.min.js").read_text(encoding="utf8"))
    html = html.replace("__REPORT__", json.dumps(report)).replace("__POINTS__", json.dumps(clouds))
    (folder / "index.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache")
    parser.add_argument("output")
    args = parser.parse_args()
    aq, bio, asap = [verified(args.cache, k) for k in SOURCES]
    data = cohorts(aq, bio, asap)
    publish(args.output, *compare(*dataset(aq)[:3], {k: v[:2] for k, v in data.items()}))
