"""Separate record duplication, identity overlap and measurement disagreement."""

import csv
import hashlib
import io
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from rdkit import rdBase

from .chemistry import inspect_smiles, preview
from .statistics import summarize


def normalize(name):
    return re.sub("[^a-z0-9]", "", name.lower())


def number(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except ValueError:
        return None


def audit(path, *, key=None, target=None, threshold=0.5):
    """Audit a UTF-8 CSV without imputing, standardizing or dropping records."""
    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError("Threshold must be finite and nonnegative")
    raw = Path(path).read_bytes()
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    names = next(reader, [])
    columns = {normalize(n): n for n in names}
    if not names or "" in columns or len(columns) != len(names):
        raise ValueError("Expected distinct nonempty CSV headers")

    def find(*aliases):
        return next((columns[a] for a in aliases if a in columns), None)

    smiles = find("smiles", "canonicalsmiles", "isomericsmiles")
    identity = key or smiles or find("inchikey", "inchi")
    structures, models = {}, []
    checked = []
    stats_rows = []
    mass, lp, group = find("molwt"), find("mollogp"), find("group")
    candidates = [columns[c] for c in ("logs", "solubility", "y") if c in columns]
    if not target and len(candidates) != 1:
        raise ValueError("Specify one LogS column with --target")
    label = target or candidates[0]
    if identity not in names or label not in names or identity == label:
        raise ValueError("Specify distinct existing --key and --target headers")
    sd = find("sd", "stddev")
    count = find(
        "occurrences", "occurences", "ocurrences", "occurrence", "nmeasurements"
    )
    source = find("source", "dataset", "datasource")
    issues, groups, seen = [], defaultdict(list), {}
    missing, sources = Counter(), Counter()
    total = valid = 0

    def flag(code, records, detail=""):
        issues.append(dict(code=code, records=records, detail=detail))

    for i, fields in enumerate(reader, 1):
        total = i
        if len(fields) != len(names):
            flag("wrong_field_count", [i], f"Expected {len(names)}, got {len(fields)}")
            continue
        row = dict(zip(names, (v.strip() for v in fields)))
        missing.update(k for k, v in row.items() if not v)
        if source:
            sources[row[source] or "(missing)"] += 1
        signature = tuple(fields)
        duplicate = signature in seen
        if duplicate:
            flag("exact_duplicate", [seen[signature], i])
        else:
            seen[signature] = i
        k, value = row[identity], number(row[label])
        if smiles:
            original = row[smiles]
            canonical, warning = inspect_smiles(original)
            checked.append(
                dict(
                    record=i,
                    original=original,
                    canonical=canonical,
                    status=warning or "ok",
                )
            )
            if warning:
                flag(warning, [i])
            if identity == smiles:
                k = canonical or ""
            if canonical:
                if canonical not in structures:
                    structures[canonical] = {}
                    if len(models) < 12 and len(structures) <= 24:
                        model = preview(canonical)
                        if model:
                            models.append(dict(key=canonical, record=i, **model))
                structures[canonical].setdefault(original, i)
        if not k:
            if not row[identity]:
                flag("missing_identity", [i])
        elif normalize(identity) == "inchikey" and not re.fullmatch(
            r"[A-Z]{14}-[A-Z]{10}-[A-Z]", k
        ):
            flag("invalid_inchikey_format", [i])
            k = ""
        if value is None:
            flag("invalid_logs" if row[label] else "missing_logs", [i])
        if k and value is not None:
            valid += 1
        if k and not duplicate:
            groups[k].append((i, value))

        n = number(row[count]) if count else None
        if count and row[count] and (n is None or n < 1 or not n.is_integer()):
            flag("invalid_count", [i])
            n = None
        stats_rows.append(
            (
                i,
                value,
                number(row.get(mass, "")),
                number(row.get(lp, "")),
                row.get(group, "") or "Unknown",
                number(row.get(sd, "")),
                n,
            )
        )
        if n == 1:
            flag("single_observation", [i])
        if sd and row[sd]:
            s = number(row[sd])
            if s is None or s < 0:
                flag("invalid_sd", [i])
            elif n == 1:
                if s > 0:
                    flag("sd_count_mismatch", [i])
            elif s > threshold:
                flag("high_reported_sd", [i], f"SD={s:g}")
        elif n is not None and n > 1:
            flag("missing_repeat_sd", [i])

    if not total:
        raise ValueError("No data records")
    for variants in structures.values():
        if len(variants) > 1:
            flag("equivalent_smiles", list(variants.values()))
    for entries in groups.values():
        if len(entries) < 2:
            continue
        flag("repeated_identity", [i for i, _ in entries])
        pairs = [(i, v) for i, v in entries if v is not None]
        if len(pairs) >= 2:
            values = [v for _, v in pairs]
            span = max(values) - min(values)
            if span > threshold:
                flag("large_logs_range", [i for i, _ in pairs], f"range={span:.6g}")
    return {
        "version": "0.9.0",
        "sha256": hashlib.sha256(raw).hexdigest(),
        "statistics": summarize(stats_rows, threshold),
        "chemistry": dict(
            rdkit=rdBase.rdkitVersion,
            column=smiles,
            records=checked,
            unique=len(structures),
            previews=models,
        ),
        "columns": dict(
            identity=identity, target=label, sd=sd, count=count, source=source
        ),
        "threshold_logS": threshold,
        "records": total,
        "records_with_key_and_finite_logs": valid,
        "distinct_keys": len(groups),
        "blank_cells_by_column": {c: missing[c] for c in names},
        "source_records": dict(sources),
        "finding_counts": dict(Counter(x["code"] for x in issues)),
        "findings": issues,
    }
