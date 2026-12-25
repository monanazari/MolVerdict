"""Descriptive audit. Independent of molecular validation and preview limits."""

from collections import defaultdict

import numpy as np


def describe(values):
    if not values:
        return {"n": 0}
    x = np.asarray(values, dtype=float)
    lo, q1, median, q3, hi = np.percentile(x, [0, 25, 50, 75, 100])
    return dict(
        n=len(x),
        mean=float(x.mean()),
        minimum=float(lo),
        q1=float(q1),
        median=float(median),
        q3=float(q3),
        maximum=float(hi),
        variance=float(x.var(ddof=1)) if len(x) > 1 else None,
        sd=float(x.std(ddof=1)) if len(x) > 1 else None,
        iqr=float(q3 - q1),
        mad=float(np.median(abs(x - median))),
    )


def summarize(rows, threshold):
    # record, LogS, mass, LogP, group, repeat SD, count
    valid = [r for r in rows if r[1] is not None]
    target = describe([r[1] for r in valid])
    groups = defaultdict(list)
    for r in valid:
        groups[r[4]].append(r[1])
    repeats = [
        r[5] for r in rows if r[6] and r[6] > 1 and r[5] is not None and r[5] >= 0
    ]
    result = dict(
        target=target,
        excluded=len(rows) - len(valid),
        groups={k: describe(v) for k, v in sorted(groups.items())},
        singles=sum(r[6] == 1 for r in rows),
        repeat_sd=describe(repeats),
        high_repeat_sd=sum(s > threshold for s in repeats),
        tukey_records=[],
        mad_records=[],
        points=[],
        predictors={},
    )
    if not valid:
        return result
    for i, y, mass, lp, group, sd, n in valid:
        outside = (
            y < target["q1"] - 1.5 * target["iqr"]
            or y > target["q3"] + 1.5 * target["iqr"]
        )
        if outside:
            result["tukey_records"].append(i)
        if (
            target["mad"]
            and 0.67448975 * abs(y - target["median"]) / target["mad"] > 3.5
        ):
            result["mad_records"].append(i)
        if mass is not None and lp is not None:
            result["points"].append([i, mass, y, lp, group, sd, n, outside])
    for j, name in [(2, "MolWt"), (3, "MolLogP")]:
        pairs = [(r[j], r[1]) for r in valid if r[j] is not None]
        if len(pairs) < 2:
            continue
        x, y = np.array(pairs).T
        result["predictors"][name] = dict(
            n=len(x),
            covariance=float(np.cov(x, y)[0, 1]),
            pearson=float(np.corrcoef(x, y)[0, 1]) if np.ptp(x) and np.ptp(y) else None,
        )
    return result
