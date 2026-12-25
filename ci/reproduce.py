"""Recompute the pinned study, then compare against reviewed JSON files."""

import argparse
import hashlib
import json
import os
import platform
import sys
import urllib.request
from importlib.metadata import version
from pathlib import Path

from ci.check import Drift, compare
from molverdict.audit import audit
from molverdict.subgroup import study
from molverdict.uncertainty import analyze
from molverdict.validation import validate

URL = "https://raw.githubusercontent.com/mcsorkun/AqSolDB/8e02b548fd9a78778ff89a5aa9a460d1a289cc3a/results/data_curated.csv"
SHA = "363a42a4e4ea8e6039758146d34efdd95cde2da81c665316cacc1869e0a805ed"


def reference(key):
    return json.loads(Path(f"results/aqsoldb-{key}.json").read_text(encoding="utf8"))


def run(source, out, report):
    if not source.exists():
        with urllib.request.urlopen(URL, timeout=60) as response:
            raw = response.read()
        compare(SHA, hashlib.sha256(raw).hexdigest(), "download")
        source.write_bytes(raw)
    raw = source.read_bytes()
    compare(SHA, hashlib.sha256(raw).hexdigest(), "input.sha256")
    report["passed"].append("Dataset SHA-256")
    stats = audit(source)
    s = stats["statistics"]
    counts = [
        stats["records"],
        stats["distinct_keys"],
        s["singles"],
        s["high_repeat_sd"],
        len(s["tukey_records"]),
        len(s["mad_records"]),
    ]
    compare([9982, 9980, 7746, 418, 82, 10], counts, "audit")
    report["passed"].append("Audit counts")
    v = validate(raw)
    u = analyze(raw)
    for protocol in u["protocols"].values():
        protocol.pop("points")
    g = study(raw)
    for key, actual in [
        ("v05", {k: x for k, x in v.items() if k != "validation"}),
        ("v051", v),
        ("v06", u),
        ("v061", g),
    ]:
        path = out / f"{key}.json"
        path.write_text(json.dumps(actual, allow_nan=False), encoding="utf8")
        compare(reference(key), json.loads(path.read_text(encoding="utf8")), key)
        report["passed"].append(key)
    report["coverage"] = {
        k: d["summary"]["scaled90"]["G4"]["coverage"] for k, d in g["protocols"].items()
    }
    # Negative control: use a disposable in-memory copy, never edit the reference.
    control = reference("v061")
    control["protocols"]["random"]["summary"]["scaled90"]["G4"]["coverage"] += 0.01
    try:
        compare(g, control, "v061")
    except Drift as exc:
        if "scaled90.G4.coverage" not in str(exc):
            raise
        report["negative_control"] = str(exc)
        report["passed"].append("Rejected +1 percentage point G4 drift")
    else:
        raise RuntimeError("Missed deliberate coverage change")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=Path("aq.csv"))
    parser.add_argument("--out", type=Path, default=Path("reports/science"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    report = dict(
        commit=os.getenv("GITHUB_SHA", "local"),
        python=sys.version,
        platform=platform.platform(),
        packages={name: version(name) for name in ("numpy", "rdkit", "pillow")},
        input_url=URL,
        expected_sha256=SHA,
        passed=[],
        status="FAILED",
    )
    try:
        run(args.csv, args.out, report)
        report["status"] = "PASSED"
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        (args.out / "provenance.json").write_text(
            json.dumps(report, indent=2), encoding="utf8"
        )
        lines = ["## Scientific regression: " + report["status"], ""] + [
            "- " + s for s in report["passed"]
        ]
        for k, v in report.get("coverage", {}).items():
            lines.append(f"- G4 scaled 90% coverage ({k}): {v:.2%}")
        if "error" in report:
            lines.append("Failure: " + report["error"])
        summary = "\n".join(lines) + "\n"
        print(summary)
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as file:
                file.write(summary)


if __name__ == "__main__":
    main()
