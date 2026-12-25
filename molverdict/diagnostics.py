"""Reference diagnostics for a single holdout under an iid Bernoulli model."""

from math import exp, fsum, lgamma, log, log1p, sqrt


def wilson(k, n, z=1.959963984540054):
    if not 0 <= k <= n or n < 1:
        raise ValueError("Invalid counts")
    p = k / n
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [max(0.0, center - h), min(1.0, center + h)]


def binomial(k, n, p):
    if not 0 < p < 1 or n < 1 or not -1 <= k <= n:
        raise ValueError("Invalid binomial parameters")
    return min(
        1.0,
        fsum(
            exp(
                lgamma(n + 1)
                - lgamma(i + 1)
                - lgamma(n - i + 1)
                + i * log(p)
                + (n - i) * log1p(-p)
            )
            for i in range(k + 1)
        ),
    )


def power(n, alternative=0.77, alpha=0.05):
    """Power of the unadjusted lower-tail test at null coverage .90."""
    lo, hi = -1, n
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if binomial(mid, n, 0.9) <= alpha:
            lo = mid
        else:
            hi = mid
    return binomial(lo, n, alternative)


def bh(values):
    if any(not 0 <= p <= 1 for p in values):
        raise ValueError("Invalid probability")
    n = len(values)
    result = [1.0] * n
    bound = 1.0
    for rank, index in reversed(
        list(enumerate(sorted(range(n), key=values.__getitem__), 1))
    ):
        bound = min(bound, n * values[index] / rank)
        result[index] = bound
    return result
