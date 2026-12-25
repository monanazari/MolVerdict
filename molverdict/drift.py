"""Distribution diagnostics for unpaired descriptor samples."""
import numpy as np


def distances(a, b):
    a, b = np.sort(a), np.sort(b)
    grid = np.union1d(a, b)
    gap = abs(np.searchsorted(a, grid, side="right") / len(a)
              - np.searchsorted(b, grid, side="right") / len(b))
    w = float(gap[:-1] @ np.diff(grid))
    cuts = np.unique(np.quantile(a, np.arange(1, 10) / 10))

    def proportions(x):
        counts = np.bincount(np.searchsorted(cuts, x), minlength=len(cuts) + 1) + .5
        return counts / counts.sum()

    p, q = proportions(a), proportions(b)
    return dict(w1=w, standardized=w / float(a.std()) if a.std() else None,
                psi=float((p - q) @ np.log(p / q)))


def domain_auc(a, b):
    """Five stratified folds, balanced ridge classifier, fold-local scaling."""
    rng = np.random.default_rng(42)
    if min(len(a), len(b)) < 5:
        raise ValueError("Need five examples per domain")
    folds = [np.array_split(rng.permutation(len(v)), 5) for v in (a, b)]
    scores = []
    for i in range(5):
        ta, tb = [np.delete(v, f[i], axis=0) for v, f in zip((a, b), folds)]
        x = np.vstack((ta, tb))
        sd = x.std(0)
        z = (x - x.mean(0)) / np.where(sd > 0, sd, 1)
        features = np.c_[np.ones(len(z)), z, z ** 2]
        weights = np.r_[np.full(len(ta), .5 / len(ta)), np.full(len(tb), .5 / len(tb))]
        labels = np.r_[np.zeros(len(ta)), np.ones(len(tb))]
        left = features.T * weights
        beta = np.linalg.solve(left @ features + .001 * np.eye(features.shape[1]),
                               left @ labels)

        def predict(v):
            u = (v - x.mean(0)) / np.where(sd > 0, sd, 1)
            return np.c_[np.ones(len(u)), u, u ** 2] @ beta

        ref = np.sort(predict(a[folds[0][i]]))
        test = predict(b[folds[1][i]])
        ranks = np.searchsorted(ref, test) + np.searchsorted(ref, test, side="right")
        scores.append(float(ranks.mean() / (2 * len(ref))))
    return float(np.mean(scores))
