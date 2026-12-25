"""Frozen AqSolDB transfer study. Run with python -m molverdict.external CACHE."""
import argparse
import json

import numpy as np
from rdkit import rdBase

from .benchmark import MODELS, dataset, errors
from .cohorts import SOURCES, cohorts, verified
from .conformal import evaluate, partition, quantile, ridge_geometry, selective
from .reliability import stability


def trial(x, y, groups, seed, external):
    fit, cal, test = partition(groups, seed, False)
    parts = {"Internal": (x[test], y[test]), **external}
    # Append only evaluation rows after training and calibration.
    xx = np.vstack([x[fit], x[cal], *(v[0] for v in parts.values())])
    yy = np.concatenate([y[fit], y[cal], *(v[1] for v in parts.values())])
    train = np.arange(len(yy)) < fit.sum()
    pred, scale = ridge_geometry(xx, yy, train)
    residual = abs(pred - yy)[~train]
    scale = scale[~train]
    losses = errors(xx, yy, ~train)
    c = int(cal.sum())
    radii = {}
    for method, factor in [("constant", np.ones_like(scale)), ("scaled", scale)]:
        for pct in (80, 90, 95):
            q = quantile(residual[:c] / factor[:c], pct / 100)
            radii[method, pct] = q * factor
    start = c
    out = {}
    for name, (_, target) in parts.items():
        s = slice(start, start + len(target))
        start = s.stop
        metrics = {}
        for (method, pct), radius in radii.items():
            summary = evaluate(residual[s], radius[s], pct / 100)
            for k in ("coverage", "width", "score"):
                metrics[f"{method}_{pct}_{k}"] = summary[k]
        for row in selective(residual[s], scale[s]):
            metrics[f"mae_{row['target']}"] = row["mae"]
            metrics[f"retained_{row['target']}"] = row["retained"]
        out[name] = dict(n=len(target), metrics=metrics,
                         mae=losses[:, s].mean(1),
                         rmse=np.sqrt((losses[:, s] ** 2).mean(1)))
    return out


def summarize(records):
    metrics = [r["metrics"] for r in records]
    return dict(
        n=records[0]["n"],
        mean={k: float(np.mean([m[k] for m in metrics])) for k in metrics[0]},
        scaled90_range=[float(f(m["scaled_90_coverage"] for m in metrics))
                        for f in (min, max)],
        lower_score_runs=sum(int(m["scaled_90_score"] < m["constant_90_score"])
                             for m in metrics),
        lower_selective_mae_runs=sum(int(m["mae_25"] < m["mae_100"]) for m in metrics),
        ranking={k: stability(records, k) for k in ("mae", "rmse")},
    )


def study(folder):
    aq, bio, asap = [verified(folder, k) for k in SOURCES]
    x, y, groups, excluded = dataset(aq)
    samples = cohorts(aq, bio, asap)
    external = {k: v[:2] for k, v in samples.items()}
    runs = [trial(x, y, groups, i, external) for i in range(30)]
    return dict(
        sources=SOURCES, rdkit=rdBase.rdkitVersion, numpy=np.__version__,
        aq_valid=len(y), excluded=excluded, models=MODELS, seeds=list(range(30)),
        flow={k: v[2] for k, v in samples.items()},
        results={k: summarize([run[k] for run in runs]) for k in runs[0]},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache")
    print(json.dumps(study(parser.parse_args().cache), indent=2, allow_nan=False))
