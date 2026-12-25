# Does uncertainty travel across assays?

[Study plan](https://github.com/monanazari/MolVerdict/issues/12) · [Aggregate evidence](../results/external-v08.json) · [Evaluation code](../molverdict/external.py)

The least novel quarter had lower error on internal tests and ASAP. On Biogen the direction reversed in every split. A distance from the training distribution is an unreliable universal proxy for prediction error.

| Evaluation | n per run | Scaled coverage at 90% | Width | Interval score, fixed → scaled | MAE, all → least novel quarter |
| --- | ---: | ---: | ---: | ---: | ---: |
| AqSolDB holdout | 1,996 | 90.02% | 5.351 | 7.373 → 6.858 | 1.278 → 0.965 |
| Biogen | 2,158 | 98.43% | 4.947 | 5.391 → 5.024 | 0.761 → 0.914 |
| ASAP | 409 | 99.99% | 5.521 | 5.365 → 5.522 | 0.800 → 0.572 |

Values average 30 random partitions of the 9,980 usable AqSolDB rows. Each uses 5,988 training rows and 1,996 calibration rows. External identities stay fixed. These runs measure sensitivity to training and calibration choices. They reuse observations and cannot serve as independent experiments.

## Reading the evidence

- The scaled method uses training leverage to vary interval width. At 90%, interval score equals width plus 20 times the distance outside the interval. Lower scores reward narrow intervals that cover the observation. Scaling improved the score in 30/30 internal, 30/30 Biogen and 2/30 ASAP runs.
- Scaled coverage ranged from 97.13% to 99.07% on Biogen and 99.76% to 100% on ASAP. Both overshot the target even at nominal 80% and 95% on average. Exchangeability with calibration data is uncertain across assays. Near-total coverage can accompany uninformative intervals.
- Across 435 pairs of partitions, MAE and RMSE winners changed 29 and 209 times internally, 0 and 0 on Biogen, and 144 and 81 on ASAP. Only the internal evaluation rotates test rows. The comparison uses the conformal training budget, unlike the larger v0.5 training sets. Pair counts are descriptive.
- Neither source supplies the comparable measurement counts and standard deviations needed to assign G4. Its undercoverage remains an open question.

## Data and exclusions

[Biogen v2](https://huggingface.co/datasets/scikit-fingerprints/Biogen_ADME_Solubility_v2) reports log10 µg/mL at pH 6.8. Subtract 3 and log10 molecular weight in g/mol to obtain log10 mol/L. Of 2,172 rows, RDKit failed parent identification on data rows 606, 829 and 1752 (one-based). Eleven more matched AqSolDB.

[ASAP KSOL](https://huggingface.co/datasets/scikit-fingerprints/ASAP_OpenADMET_KSOL) reports kinetic solubility in µM. Take log10 and subtract 6. The 477 rows yielded 409 connectivity groups. No retained groups matched the other assay.

We compare the first 14 characters of fragment-parent InChIKeys, also blocking original AqSolDB keys. We exclude shared identities symmetrically between external sets after screening against the source. Descriptors use supplied structures. Within a group we take component-wise medians of descriptors and log concentrations. This can pool stereoisomers and mask real differences. Close analogues can remain. AqSolDB uses published descriptors while external descriptors are computed locally. Assay effects, chemical composition and descriptor differences cannot be separated here.

All eligible external rows serve only as evaluation data. Published within-assay splits are irrelevant to this transfer question. Harmonizing units leaves differences in pH and protocol intact. This is a retrospective transport study.

## Reproduce

From the repository root with Python 3.13, use an empty cache to fetch all three hash-verified snapshots.

```sh
python -m pip install -r ci/requirements.txt
python -m molverdict.external .cache/external > replay.json
```

Compare the flow counts and metrics against the linked evidence. Floating-point details can vary by platform. The standard CI suite checks isolation, conversions and exclusions. The full cross-assay replay is run separately.
