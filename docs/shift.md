# Why did Biogen reverse?

[Study plan](https://github.com/monanazari/MolVerdict/issues/14) · [Results](../results/shift-v09.json) · [Frozen protocol](external.md)

Selecting the least novel quarter shifts mean Biogen predictions upward by 0.520 log units. Observations rise by only 0.197. The model already overpredicts by 0.578 on average and the selection increases that bias to 0.901.

![Offline Biogen explorer](shift.png)

Define the gap as quarter MAE minus full MAE. Each entry averages 30 splits. Positive values mean selection hurts.

| Cohort | Frozen gap | Central outcomes | Cross-fitted offset | Domain AUC |
| --- | ---: | ---: | ---: | ---: |
| AqSolDB | −0.313 | −0.175 | −0.313 | reference |
| Biogen | +0.153 | +0.216 | −0.110 | 0.873 |
| ASAP | −0.228 | −0.279 | −0.114 | 0.944 |

## Accounting for the reversal

For signed error e = prediction − observation, MAE equals mean max(e, 0) plus mean max(−e, 0). Both means include zeros. Selection adds 0.238 in Biogen overprediction cost and removes 0.085 in underprediction cost. All 30 training splits show a positive net gap. They reuse the external samples.

We also decompose the mean prediction change into fitted ridge coefficients times changes in descriptor means. Molecular weight contributes +0.401, ring count +0.309 and heavy atom count −0.346. Correlation makes individual terms sensitive to representation. These are model contributions, not causal effects.

## Sensitivity and limits

- Central outcomes restrict both groups to the cohort's 10th through 90th observed percentiles, keeping the original novelty cutoff. The reversal survives this check.
- Offset adjustment splits each evaluation set into two random halves per seed. Subtract the opposite half's mean signed error from each prediction. Selection stays fixed. The sign flips on Biogen. This exploratory check uses target labels and cannot establish prospective performance. A future study needs an untouched assay.
- Neither check separates assay conditions, descriptor computation, chemical composition or other sources of bias. The checks were chosen after the original reversal was observed.

## Measuring population differences

We compare all usable AqSolDB descriptors with each external cohort. Empirical Wasserstein distance integrates absolute CDF gaps. Divide by the source standard deviation for comparison. Population stability index uses unique reference decile cuts with 0.5 added per bin. PSI depends on binning.

Domain classification uses balanced ridge least squares on standardized descriptors and their squares with five stratified folds. Scaling is fit inside each training fold. AUC averages held-out ranking performance with half credit for ties. Related structures may span folds. ASAP is easier to distinguish yet benefits from selection. Separability alone cannot explain the reversal.

## Replay

Install the dependencies in `ci/requirements.txt` and run from the project root.

```sh
python -m molverdict.shift .cache/external reports/shift
```

Open `reports/shift/index.html` in a WebGL browser. The embedded Three.js scene shows seed 0. Tables summarize all splits. Each cohort rescales the axes separately. The JSON file contains aggregate results. The local HTML includes point-level observations, so check the source terms before redistribution. CI checks the archived comparison and synthetic examples. Replaying all source files is a separate command.
