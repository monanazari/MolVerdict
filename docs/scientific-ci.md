# Scientific CI and artifact delivery

The [workflow](../.github/workflows/test.yml) runs on pushes, pull requests, manual dispatch and Mondays at 05:19 UTC. Scheduled and manual runs become available when this workflow reaches the default branch. The workflow token has read access to repository contents.

## Contract

1. **Compatibility.** Install on Python 3.10 and 3.13, run the Python suite, exercise the CLI and check PCA eigenpairs on Node 24.
2. **Reproduction.** Use Python 3.13 and the [pinned numerical dependencies](../ci/requirements.txt) on Ubuntu 24.04. Download the pinned AqSolDB file, verify its SHA-256, check audit counts and recompute the four aggregate references in results/. Test arrays in order, require identical keys, types and counts, and compare finite floats with relative tolerance 1e-7 and absolute tolerance 1e-9. A temporary copy changes random G4 coverage by one percentage point. The comparator must reject this change at the expected field.
3. **Delivery.** After both gates pass, build the source archive and wheel, install the wheel outside the checkout, run the CLI, verify offline assets and upload the two distributions with SHA256SUMS. Download from the Actions run for 14 days. No registry deployment or automatic merge is configured.

The scientific-evidence artifact contains aggregate JSON snapshots produced before exit and a provenance report. Its status and first failing path explain a mismatch. A download or dependency failure is an infrastructure failure, not evidence that the underlying experiment changed. The raw CSV and embedded dashboard are excluded from evidence.

## Replay locally

From the repository root in an isolated Python 3.13 environment:

```sh
python -m pip install -r ci/requirements.txt
python -m unittest discover -s tests -v
node tests/pca.test.cjs
python -m ci.reproduce --csv aq.csv --out reports/replay
```

Use a new output directory. A missing input is downloaded automatically. The runner never rewrites reference files. Review any baseline change together with its code, evidence and rationale. References live in the same repository and require human review. CI checks numerical reproducibility, not external validity or scientific correctness.

## Numerical boundary case

The [initial PR run](https://github.com/monanazari/MolVerdict/actions/runs/51710296602) rejected a one-row discrepancy at the 75% selective retention boundary on scaffold seed 26. The original comparison used an exact floating-point cutoff. The revised rule includes scores at most 1e-12 above the cutoff. The reference change affects only scaffold seed 28 at 75% retention (777 to 778 of 1,024 rows) and its corresponding aggregate retention and MAE. Historical values remain available in the parent revision. Coverage and interval scores are unchanged.
