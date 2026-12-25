"""Split conformal regression with training-only ridge geometry."""

from math import ceil
import numpy as np


def partition(groups, seed, grouped):
    units = groups if grouped else np.arange(len(groups))
    perm = np.random.default_rng(seed).permutation(np.unique(units))
    k = len(perm) // 5
    if not k:
        raise ValueError("Need at least five distinct split units")
    test = np.isin(units, perm[:k])
    cal = np.isin(units, perm[k : 2 * k])
    return ~(test | cal), cal, test


def ridge_geometry(x, y, fit):
    """Return predictions and a positive, outcome-independent novelty scale."""
    train = x[fit]
    sd = train.std(0)
    z = (x - train.mean(0)) / np.where(sd > 0, sd, 1)
    a = z[fit]
    gram = a.T @ a + np.eye(a.shape[1])
    center = y[fit].mean()
    coef = np.linalg.solve(gram, a.T @ (y[fit] - center))
    projection = np.linalg.solve(gram, z.T).T
    h = np.maximum(0, (projection * z).sum(1))
    # Normalize by training-set mean leverage so the scale is dimensionless.
    return center + z @ coef, np.sqrt(1 + h / max(h[fit].mean(), 1e-12))


def quantile(scores, level):
    scores = np.asarray(scores, float)
    if (
        not 0 < level < 1
        or scores.ndim != 1
        or not np.isfinite(scores).all()
        or np.any(scores < 0)
    ):
        raise ValueError("Invalid coverage or calibration scores")
    k = ceil((len(scores) + 1) * level)
    if k > len(scores):
        raise ValueError("Calibration set too small for a finite interval")
    return float(np.partition(scores, k - 1)[k - 1])


def evaluate(error, radius, level):
    miss = np.maximum(error - radius, 0)
    return dict(
        n=len(error),
        covered=int((error <= radius).sum()),
        coverage=float((error <= radius).mean()),
        width=float(2 * radius.mean()),
        score=float((2 * radius + 2 * miss / (1 - level)).mean()),
    )


def selective(error, scale):
    """Include all ties at a cutoff. Retention uses no observed test errors."""
    out = []
    for pct in [25, 50, 75, 100]:
        cut = np.sort(scale)[ceil(len(scale) * pct / 100) - 1]
        # Treat solver roundoff at the threshold as a tie on all platforms.
        keep = scale <= cut + 1e-12
        out.append(
            dict(target=pct, retained=float(keep.mean()), mae=float(error[keep].mean()))
        )
    return out
