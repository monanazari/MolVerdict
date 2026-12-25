# MolVerdict

[![Tests](https://github.com/monanazari/MolVerdict/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/monanazari/MolVerdict/actions/workflows/test.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![RDKit](https://img.shields.io/badge/Cheminformatics-RDKit-16675e)

**How often does the winning model change when you change the test set?** MolVerdict audits aqueous solubility data and compares regression baselines across repeated holdouts. An offline Three.js dashboard connects model rankings to individual trials.

![Interactive benchmark showing the error for each model and split, with scaffold holdouts and RMSE selected](docs/benchmark.png)

[Methods and data contract](docs/methods.md) · [Trial results](results/aqsoldb-v05.json) · [Release history](CHANGELOG.md)

## Distribution shift diagnosis

On Biogen, selection amplified overprediction. [Explore the residual decomposition, sensitivity checks and offline Three.js view](docs/shift.md).

## External validation

Selecting the least novel quarter reduced error on ASAP and increased it on Biogen across all 30 partitions. [Explore the two-assay validation study](docs/external.md).

## Findings on AqSolDB

The audit processed 9,982 records. Two failed RDKit sanitization, leaving 9,980 records for the benchmark. Each of 60 splits evaluated a training-mean baseline and three ridge penalties. All four models used the same test rows within each split.

| Holdout unit | Error metric | Pairs with different winners | Mean Kendall τ-b |
| --- | --- | ---: | ---: |
| Row | MAE | 29 / 435 (6.7%) | 0.978 |
| Row | RMSE | 219 / 435 (50.3%) | 0.762 |
| Murcko scaffold | MAE | 176 / 435 (40.5%) | 0.865 |
| Murcko scaffold | RMSE | 281 / 435 (64.6%) | 0.549 |

Each row compares all pairs of 30 runs. The runs share observations. These percentages describe this experiment and cannot establish the probability of a future ranking change. Scaffold test sizes ranged from 850 to 5,692 records, so test size and chemical composition both varied.

## Run a local audit

From the repository root, use Python 3.10 or later in a virtual environment.

```sh
python -m pip install .
python -m molverdict audit examples/identity.csv --out reports/identity
```

Open `reports/identity/index.html` to inspect canonical SMILES, duplicate identities, invalid structures and simulated 3D conformers. Use a fresh output directory for each run.

## Reproduce the benchmark

Download the [pinned AqSolDB snapshot](https://github.com/mcsorkun/AqSolDB/blob/8e02b548fd9a78778ff89a5aa9a460d1a289cc3a/results/data_curated.csv) as `aq.csv` in the repository root.

```sh
python -m molverdict.benchmark aq.csv reports/stability
```

Open `reports/stability/dashboard.html` in a WebGL browser. Select a metric and holdout scheme, then click a point to inspect its seed, error and test size. Compare `benchmark.json` with the [reference output](results/aqsoldb-v05.json).

The dashboard embeds the input CSV. Review data permissions before sharing generated reports. The PCA view describes the complete dataset. The benchmark separately fits preprocessing on each training partition.

## Subgroup reliability

![Repeated cross-fitted coverage and group diagnostics](docs/subgroup.png)

G4 fell below the 90% target in all 20 repeats under each split design. The shortfall was concentrated in 83 of 183 records with an empty Murcko scaffold. With these records omitted from scoring, coverage was 91.15% by row and 90.25% by scaffold. The empty key pools diverse structures. This observation does not identify a cause.

```sh
python -m molverdict.subgroup aq.csv reports/subgroups
```

[Study results](results/aqsoldb-v061.json) · [Protocol and limitations](docs/methods.md)


## Prediction intervals

![Seed-zero interval misses and coverage across 30 splits](docs/intervals.png)

At 90% nominal coverage, leverage-scaled intervals averaged **90.02%** coverage on random holdouts but **76.72%** in subgroup G4. Group sizes vary. [Explore the results](results/aqsoldb-v06.json) and [read the assumptions](docs/methods.md).

```sh
python -m molverdict.uncertainty aq.csv reports/uq
```

Open `reports/uq/dashboard.html` to compare calibration methods, inspect misses and review selective error.


## Statistical validation

![Three.js matched-size sensitivity and paired bootstrap intervals](docs/validation.png)

On the same scaffold splits, matching the test count to 800 rows changed RMSE winner disagreement from 64.60% to 62.35% on average. In scaffold split 0, resampling whole groups produced an interval about 9.6 times as wide as resampling individual rows. One group dominated this split. See [methods and limitations](docs/methods.md#051--statistical-validation) and [full results](results/aqsoldb-v051.json).

```sh
python -m molverdict.validation aq.csv reports/validation
```


## Scientific CI and delivery

[How the workflow works](docs/scientific-ci.md) · [GitHub Actions runs](https://github.com/monanazari/MolVerdict/actions/workflows/test.yml)

Each run verifies the input digest, replays four AqSolDB studies and tests whether a one-percentage-point change in G4 coverage is detected. Successful runs deliver a smoke-tested wheel, source archive and checksums. Download the scientific evidence separately for provenance and aggregate results.

## Engineering and validation

- [Data quality](molverdict/audit.py) and [chemical identity](molverdict/chemistry.py) preserve original record numbers for review.
- [Benchmark design](molverdict/benchmark.py) and [statistical analysis](molverdict/reliability.py) cover rank agreement, paired bootstrap intervals and a sign-flip test on a fixed holdout.
- [PCA](molverdict/pca.js) and [Three.js visualization](molverdict/bench.js) run locally in the browser.

Run the Python tests and JavaScript eigenpair checks with Node.js installed.

```sh
python -m unittest discover -s tests -v
node tests/pca.test.cjs
```

## Data and acknowledgments

Sorkun, Khetan and Ertl (2019). [AqSolDB, a curated reference set of aqueous solubility and 2D descriptors for a diverse set of compounds](https://www.nature.com/articles/s41597-019-0151-1). Scientific Data.

Bundled browser libraries include [Three.js](molverdict/THREE-LICENSE.txt) and [Papa Parse](molverdict/PAPA-LICENSE.txt).
