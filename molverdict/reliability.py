"""Rank concordance and conditional paired inference."""

from itertools import combinations

import numpy as np


def ranks(x):
    a = np.asarray(x)
    return np.array([1 + (a < v).sum() + 0.5 * ((a == v).sum() - 1) for v in a])


def concordance(a, b):
    x, y = ranks(a), ranks(b)
    if not np.ptp(x) or not np.ptp(y):
        return None, None
    i, j = np.triu_indices(len(x), 1)
    u, v = np.sign(x[i] - x[j]), np.sign(y[i] - y[j])
    return float(u @ v / np.sqrt((u @ u) * (v @ v))), float(np.corrcoef(x, y)[0, 1])


def stability(trials, metric):
    scores = np.array([t[metric] for t in trials])
    pairs = list(combinations(scores, 2))
    changes = sum(
        set(np.flatnonzero(a == a.min())) != set(np.flatnonzero(b == b.min()))
        for a, b in pairs
    )
    correlations = [concordance(a, b) for a, b in pairs]

    def average(values):
        valid = [x for x in values if x is not None]
        return float(np.mean(valid)) if valid else None

    wins = scores == scores.min(axis=1, keepdims=True)
    return dict(
        mean=scores.mean(axis=0).tolist(),
        wins=wins.sum(axis=0).tolist(),
        pairs=len(pairs),
        different_winners=changes,
        tau_b=average(c[0] for c in correlations),
        spearman=average(c[1] for c in correlations),
    )


def paired(delta, draws=5000, seed=2026):
    """Resample matched test cases. Sign flips assume exchangeability under H0."""
    d = np.asarray(delta, dtype=float)
    rng = np.random.default_rng(seed)
    boot, extreme = [], 0
    for start in range(0, draws, 100):
        shape = (min(100, draws - start), len(d))
        boot.extend(rng.choice(d, size=shape).mean(axis=1))
        flips = 2 * rng.integers(2, size=shape) - 1
        extreme += int((abs((flips * d).sum(axis=1)) >= abs(d.sum())).sum())
    sd = d.std(ddof=1)
    return dict(
        delta_mae=float(d.mean()),
        ci95=np.percentile(boot, [2.5, 97.5]).tolist(),
        dz=float(d.mean() / sd) if sd else None,
        p=(extreme + 1) / (draws + 1),
        draws=draws,
        seed=seed,
        n=len(d),
    )
