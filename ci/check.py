"""Fail closed on schema drift, nonfinite results or numerical regressions."""

import math


class Drift(ValueError):
    pass


def compare(expected, actual, path="root"):
    if isinstance(expected, dict) and isinstance(actual, dict):
        if expected.keys() != actual.keys():
            raise Drift(
                f"{path}: changed keys {sorted(expected.keys() ^ actual.keys())}"
            )
        for key in expected:
            compare(expected[key], actual[key], f"{path}.{key}")
        return
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            raise Drift(f"{path}: expected {len(expected)} items, got {len(actual)}")
        for i, (left, right) in enumerate(zip(expected, actual)):
            compare(left, right, f"{path}[{i}]")
        return
    if type(expected) is float and type(actual) is float:
        if math.isfinite(actual) and math.isclose(
            expected, actual, rel_tol=1e-7, abs_tol=1e-9
        ):
            return
    elif type(expected) is type(actual) and expected == actual:
        return
    raise Drift(f"{path}: expected {expected!r}, got {actual!r}")
