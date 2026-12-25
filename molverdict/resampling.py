"""Paired holdout sensitivity. Inputs are absolute errors, models by cases."""

import numpy as np


def bootstrap(delta, groups, draws=5000, seed=510):
    """Resample whole groups, retaining the row-weighted estimand."""
    d = np.asarray(delta, float)
    _, ids, counts = np.unique(groups, return_inverse=True, return_counts=True)
    ids = ids.ravel()
    if len(counts) < 2 or d.shape != ids.shape or not np.isfinite(d).all():
        raise ValueError("Expected finite paired losses from multiple groups")
    totals = np.bincount(ids, weights=d)
    rng = np.random.default_rng(seed)
    estimates = []
    for start in range(0, draws, 100):
        sample = rng.integers(len(counts), size=(min(100, draws - start), len(counts)))
        estimates.extend(totals[sample].sum(1) / counts[sample].sum(1))
    return np.percentile(estimates, [2.5, 97.5]).tolist()


def dependence(delta, groups):
    _, ids, sizes = np.unique(groups, return_counts=True, return_inverse=True)
    keep = ids.ravel() != sizes.argmax()
    return dict(
        n=len(groups),
        clusters=len(sizes),
        largest=int(sizes.max()),
        effective_groups=float(len(groups) ** 2 / np.sum(sizes.astype(float) ** 2)),
        delta=float(delta.mean()),
        without_largest=float(delta[keep].mean()),
        row_ci=bootstrap(delta, np.arange(len(delta))),
        cluster_ci=bootstrap(delta, groups),
        reduced_ci=bootstrap(delta[keep], groups[keep]),
    )


def matched(errors, seed, size=800, repeats=100):
    if errors.shape[1] < size:
        raise ValueError("Test set smaller than matched sample")
    rng = np.random.default_rng(5100 + seed)
    samples = np.stack(
        [rng.choice(errors.shape[1], size, replace=False) for _ in range(repeats)]
    )
    subset = errors[:, samples]
    return {"mae": subset.mean(-1).T, "rmse": np.sqrt((subset**2).mean(-1)).T}


def agreement(scores):
    """Per repeat: compare all pairs of seeds, allowing ties."""
    a = np.asarray(scores)
    i, j = np.triu_indices(a.shape[1], 1)
    w = a == a.min(axis=2, keepdims=True)
    changes = np.any(w[:, i] != w[:, j], axis=2).mean(axis=1)
    u, v = np.triu_indices(a.shape[2], 1)
    signs = np.sign(a[:, :, u] - a[:, :, v])
    ranks = np.sign(a[:, :, :, None] - a[:, :, None, :]).sum(axis=3)

    def cosine(x):
        norm = np.linalg.norm(x, axis=2, keepdims=True)
        z = x / np.where(norm == 0, np.nan, norm)
        return np.nanmean((z[:, i] * z[:, j]).sum(2), axis=1)

    return dict(disagreement=changes, tau_b=cosine(signs), spearman=cosine(ranks))
