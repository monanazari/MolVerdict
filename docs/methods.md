# MolVerdict · Data Forensics

A read-only audit of aqueous solubility tables. Follow each finding back to CSV records before deciding what to change. The audit command preserves the input. The separate benchmark command fits regression baselines.

## Quick start

Install with Python 3.10+ using `python -m pip install .`. From the repository root:

```sh
python -m molverdict audit examples/demo.csv --out reports/demo
python -m unittest discover -s tests -v
```

Open reports/demo/index.html or consume reports/demo/audit.json. Use a fresh output directory for each run. Optional installation with `python -m pip install .` adds the `molverdict` command.

## Data contract

Use a UTF-8 comma-separated table with a header. Verify that your target is already log10(mol/L). No unit conversion or chemistry normalization is performed.

```sh
python -m molverdict audit data/aqsoldb.csv --key SMILES --target Solubility --threshold 0.5 --out reports/first
```

- Identity priority is SMILES, InChIKey, InChI. SMILES is canonicalized with RDKit. Other keys use trimmed case-sensitive strings. Only InChIKey has a format check. Explicit --key and --target use exact header names. A blank key does not fall back to another identifier.
- Automatic targets are LogS, Solubility or Y. Ambiguous headers require an explicit choice. Header matching ignores punctuation and case.
- Optional SD, Occurrences and Source fields support aggregate review. Missing columns are reported as unavailable. Source counts describe rows, including copies. Source is never inferred from ID.
- Blank means whitespace or empty. Nonfinite numeric targets are invalid. Malformed row widths are flagged and omitted from field checks. Record numbers start at 1 after the header.
- Exact duplicates match all parsed fields before trimming. Keep the first for group comparisons. Repeated keys do not prove independent measurements. Distinct keys include rows with missing targets.
- Each range is max minus min across finite values for a key. Reported SD comes from the input. Both checks use a strict greater-than threshold in LogS units. The shared 0.5 default is illustrative, not a validated cutoff. Do not equate SD with range or experimental error.
- A single observation is informational. Missing SD does not imply zero variability. Review assay conditions before attributing disagreement to error. Counts are events, not unique rows or quality scores.

## Worked example

[Input](../examples/demo.csv) · [HTML](../examples/demo-report/index.html) · [JSON](../examples/demo-report/audit.json)

Synthetic values only. Record 2 copies record 1. Records 1 and 3 share CCO but differ by 0.9 LogS. Record 3 separately reports SD 0.65. Four rows have a usable key and finite target, including the copy. Thirteen events include informational flags.

## Reproducibility

The report records a SHA-256 digest of the original bytes, resolved columns, tool version and threshold. The audit runs locally in memory. Treat reports as potentially sensitive because they include source labels and record references. CI tests Python 3.10 and 3.13 on push and pull request. The demo uses synthetic records. The full AqSolDB run is described below.

Background: [AqSolDB dataset paper](https://www.nature.com/articles/s41597-019-0151-1).


## v0.2 Chemical identity

[Interactive offline demo](../examples/identity-report/index.html) · [Synthetic input](../examples/identity.csv)

Run python -m molverdict audit examples/identity.csv --out reports/identity
RDKit parses plain SMILES, sanitizes the graph and removes atom maps before isomeric canonicalization. Preserve isotopes, charges and specified stereo. No tautomer merging or salt stripping. Invalid structures are excluded from SMILES grouping. Explicit non-SMILES keys override grouping. Reports contain original SMILES.
Three.js 0.160.1 (MIT) renders up to 12 successful single-fragment ETKDGv3 previews from the first 24 distinct graphs with a limit of 60 atoms before adding H. These are illustrative conformers. Requires WebGL. The demo-report folder preserves the v0.1 reference output.

## 0.3 • Statistical quality and offline atlas

Reproduce the audited snapshot from Sorkun et al., AqSolDB (2019), doi:10.1038/s41597-019-0151-1.
Source https://github.com/mcsorkun/AqSolDB/blob/8e02b548fd9a78778ff89a5aa9a460d1a289cc3a/results/data_curated.csv
SHA-256 363a42a4e4ea8e6039758146d34efdd95cde2da81c665316cacc1869e0a805ed

~~~sh
curl -L https://raw.githubusercontent.com/mcsorkun/AqSolDB/8e02b548fd9a78778ff89a5aa9a460d1a289cc3a/results/data_curated.csv -o aq.csv
python -m molverdict audit aq.csv --out reports/aq
~~~

Open index.html for numerical summaries and atlas.html for the complete MolWt, LogS, MolLogP triples. Finite target rows include structure warnings and copies. Sample variance uses n−1. Quartiles use linear interpolation. Tukey fences use 1.5 IQR, modified Z uses 0.67448975 times deviation over raw MAD (skipped at zero MAD). Only count >1 and nonnegative finite SD contribute to repeat statistics. Correlations use pairwise complete values. The cloud uses robust nonlinear display scaling by default. Switch to linear to inspect ranges. Synthetic examples are historical fixtures.

Reference run 9982 records, 2236 with repeat SD, 418 above 0.5, 82 Tukey flags and 10 modified Z flags. RDKit 2026.09.3 flagged records 4793 and 5044 during sanitization.

## 0.4 • Offline research workspace

Run the AqSolDB command above in a fresh output directory and open dashboard.html alongside the original audit. The dashboard embeds the full CSV, so only share it when permitted. User imports stay in browser memory. Three.js and Papa Parse 5.5.3 are bundled with licenses. Requires WebGL and Web Crypto. Print to PDF or export JSON (includes the selected record).

One target (Solubility, LogS or Y) and at least three varying supported descriptors are required. The CLI also needs a chemical key and complete MolWt/MolLogP/target triples to offer visualization. Use UTF-8 input with exact AqSolDB header spelling. Limits: 4–100000 complete records, 20 groups. Missing target or descriptor cells exclude the row. Imported data do not trigger RDKit.

Sample-standardized descriptors, Jacobi eigendecomposition, descending variance. Score signs are arbitrary. All group views share one basis. The optional asinh display transformation preserves raw scores. Gaussian violin densities use the larger of 1% of the plotted range and 1.06 × sample SD × n^(-1/5), normalized per group. No significance tests implied. Run node tests/pca.test.cjs for eigenpair checks.

## 0.5 • Benchmark stability

Run the following after downloading the pinned AqSolDB snapshot above. Use a fresh output folder.

~~~sh
python -m molverdict.benchmark aq.csv reports/stability
~~~

Open dashboard.html or inspect benchmark.json. The HTML embeds the original CSV. Imported CSVs do not train models. The fixed panel is hidden on input hash mismatch.

- Exclude unparseable structures and nonfinite descriptors or targets. Use the same eight descriptors as the PCA workspace, without PCA. Center and scale features on training rows only. Compare the training mean with ridge penalties 1, 100 and 1000 under the sum-of-squares objective.
- Seeds 0–29 each hold out one fifth of rows or one fifth of unique RDKit Murcko scaffolds rounded down. Empty scaffolds share one group. Test sizes vary markedly. Report unweighted averages across splits. Do not treat 435 overlapping seed pairs as independent observations.
- Winner changes compare sets of lowest-error models. Tied winners each count a win. Kendall tau-b and Spearman use midranks and omit undefined correlations.
- Fixed contrast on random seed 0 only: absolute error of Ridge 1 minus Ridge 1000. Resample paired test rows 5000 times for a percentile interval. Flip paired signs 5000 times under exchangeability for a two-sided test with plus-one correction. Cohen dz divides the mean difference by its sample SD. This conditions on fitted models and assumes independent test cases. Structural dependence can make the interval optimistic. No inference about all splits or model families.
- Reproduction snapshot: RDKit 2026.09.3, NumPy 2.5.5. See results/aqsoldb-v05.json for all scores and input SHA-256. Benchmark JSON contains aggregate errors only.
## 0.5.1 • Statistical validation

[Protocol recorded before execution](https://github.com/monanazari/MolVerdict/issues/4) · [Results](../results/aqsoldb-v051.json)

Run `python -m molverdict.validation aq.csv reports/validation` on the pinned snapshot. Use a fresh directory. This protocol assumes 30 scaffold splits with at least 800 test cases each. Open dashboard.html. The validation and benchmark panels use the embedded CSV and disappear when a different file is imported.

### Test size and chemical composition

For each original seed, use NumPy default_rng with seed 5100 plus the split seed. Draw 800 distinct test rows 100 times. Share each draw across models. For each repeat compare the 435 unordered seed pairs. A change means the minimum-error sets differ. Report the mean and empirical 2.5th and 97.5th percentiles over 100 repeats. These describe conditional subsampling variability, not confidence intervals for new datasets. The JSON arrays for scores and agreement use [mean, lower, upper]. The sphere height is a separate within-seed comparison against the full test winner.

| Metric | Full | Matched mean | Central 95% of repeats | Exclude tests containing the empty scaffold |
|---|---:|---:|---:|---:|
| MAE | 40.46% | 43.35% | 33.10–50.34% | 38.89% |
| RMSE | 64.60% | 62.35% | 52.18–68.05% | 62.70% |

The empty Murcko string groups 2,940 rows together. Dropping the two splits that hold out this group leaves 28 seeds. This sensitivity check changes the set of comparisons. Matching test size does not match training size, remove structural differences or prove causality. Subsampling adds noise.

### Dependence within scaffold groups

Scaffold seed 0 contains 2,868 test rows from 389 scaffolds. For each row subtract the Ridge 1000 absolute error from the Ridge 1 absolute error. Resample either rows or whole groups with replacement, drawing as many units as observed. Each interval uses 5,000 draws with seed 510. Divide the summed errors by the resampled row count, retaining the row-weighted estimand. Removing the largest test group changes the population and does not refit either model.

The largest group contributes 1,753 rows. Inverse concentration, the squared total count divided by the sum of squared group counts, equals 2.63. This measures weight imbalance, not independent sample size. Bootstrap percentile coverage may be poor with such dominant groups. Intervals condition on one fitted comparison, excluding uncertainty from training, split choice and dependence across scaffolds.
## 0.6.0 · Prediction interval audit

[Protocol](https://github.com/monanazari/MolVerdict/issues/6) · [Aggregate results](../results/aqsoldb-v06.json)

Use the pinned AqSolDB CSV and a new directory. Run `python -m molverdict.uncertainty aq.csv reports/uq`. This also rebuilds the v0.5.1 validation panel and inherits its sample size requirements. The HTML embeds the CSV. Local uncertainty.json includes seed-zero points [CSV record, group, measured LogS, predicted LogS, scale]. The repository copy omits these points.

For seeds 0–29, permute rows or unique Murcko scaffolds. The first fifth goes to test, the next fifth to calibration (rounded down), and the rest to fit. Scaffold row counts vary. Fit a new Ridge 1 on training-standardized features. These fits have less training data than the v0.5 benchmark.

For a standardized row z and training design X, define ridge leverage h = zᵀ(XᵀX + I)⁻¹z. The fixed scale is either one or sqrt(1 + h / mean training leverage), with a 1e-12 denominator floor. This is a geometric heuristic, not a posterior variance. The radius is scale times the k-th smallest absolute calibration error divided by its own scale, where k = ceil((n_cal + 1) × nominal coverage). Reject insufficient calibration counts. Boundaries count as covered.

Score = width + 2 × distance outside interval / (1 − nominal coverage). Lower is better at a fixed target. Results average split metrics equally. Subgroups average only over splits containing them. Min–max ranges are descriptive. No independence is assumed between overlapping runs. Selective MAE retains low-scale rows first with all cutoff ties. This changes the evaluation population.

Split conformal has marginal coverage under exchangeability of calibration and test scores conditional on the fitted procedure. It offers no automatic subgroup, per-molecule or scaffold-shift guarantee. G4 is small and defined partly through measurement variability. Its observed coverage gap does not establish a cause. The viewer shows seed zero and summary tables show split means. The viewer uses equal asinh scaling for error and radius. Other imported files hide precomputed panels.

## 0.6.1 · Subgroup reliability

[Protocol](https://github.com/monanazari/MolVerdict/issues/8) · [Results](../results/aqsoldb-v061.json)

Run `python -m molverdict.subgroup aq.csv reports/subgroups` with the pinned AqSolDB snapshot in a fresh output directory. This also regenerates the previous benchmark and uncertainty panels. Local HTML embeds the original data. The subgroup JSON contains aggregates only.

### Estimand

For each seed 100–119, randomly partition rows or unique Murcko keys into five blocks. Rotate test and calibration blocks, fitting Ridge 1 on the remaining three. Standardize on the training block only. Each record contributes one test hit per repeat. Weight each record equally even when scaffold folds differ in size. The graph shows 20 repeats × 5 groups for the selected design, method and target. Width is mean interval length in LogS. Unlike v0.6, every row is tested once in each repeat.

### Sensitivity

For scaled 90% intervals, average hit indicators per record before resampling. Use 5,000 scaffold bootstrap draws and 5,000 size-matched samples of 183 other rows without replacement per sample (seed 610). The latter controls sample size alone. It does not match chemistry or measurement conditions. The bootstrap holds predictions fixed, ignores refitting variability, and treats the empty scaffold as one cluster. Report central percentile ranges as sensitivity diagnostics. Check the effect of removing the largest cluster from scoring without refitting. The additional leave-one-other-cluster-out range is exploratory.

### Single-split diagnostic

Use one random holdout (seed 120) for the scaled 90% analysis. Compute two-sided 95% Wilson bounds and lower-tail binomial probabilities under 0.90, then adjust the five probabilities with Benjamini–Hochberg. Report unadjusted power at true coverage 0.77 and alpha 0.05. These are idealized independent-case calculations. Shared calibration, structural dependence and prior selection of G4 limit inference. The adjustment does not cover every exploratory comparison. Reusing the same snapshot is not external replication. Group membership depends on observed measurements and is not a prospective predictor.
