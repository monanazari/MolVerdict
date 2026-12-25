# MolVerdict · Data Forensics

A read-only audit of aqueous solubility tables. Follow each finding back to CSV records before deciding what to change. No training, imputation or automatic deletion.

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

[Input](examples/demo.csv) · [HTML](examples/demo-report/index.html) · [JSON](examples/demo-report/audit.json)

Synthetic values only. Record 2 copies record 1. Records 1 and 3 share CCO but differ by 0.9 LogS. Record 3 separately reports SD 0.65. Four rows have a usable key and finite target, including the copy. Thirteen events include informational flags.

## Reproducibility

The report records a SHA-256 digest of the original bytes, resolved columns, tool version and threshold. The audit runs locally in memory. Treat reports as potentially sensitive because they include source labels and record references. CI tests Python 3.10 and 3.13 on push and pull request. The demo is synthetic and has not been validated against a full AqSolDB release.

Background: [AqSolDB dataset paper](https://www.nature.com/articles/s41597-019-0151-1).


## v0.2 Chemical identity

[Interactive offline demo](examples/identity-report/index.html) · [Synthetic input](examples/identity.csv)

Run python -m molverdict audit examples/identity.csv --out reports/identity
RDKit parses plain SMILES, sanitizes the graph and removes atom maps before isomeric canonicalization. Preserve isotopes, charges and specified stereo. No tautomer merging or salt stripping. Invalid structures are excluded from SMILES grouping. Explicit non-SMILES keys override grouping. Reports contain original SMILES.
Three.js 0.160.1 (MIT) renders up to 12 successful single-fragment ETKDGv3 previews from the first 24 distinct graphs with a limit of 60 atoms before adding H. These are illustrative conformers. Requires WebGL. The demo-report folder preserves the v0.1 reference output.
