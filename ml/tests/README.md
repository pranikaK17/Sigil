# Tests

Run with `pytest ml/tests/ -v` from the repository root.

## test_no_leakage.py

The critical test. Asserts:

1. No patient ID appears in more than one group within a fold
2. Every patient appears in exactly one test set across all folds

If this fails, results are invalid. Fix before doing anything else.

## Tests to add as the pipeline grows

- Cleaned arrays contain no NaN values
- Screened arrays have exactly 300 columns per fold
- Each panel contains exactly 12 markers
- Gram matrices have 1.0 on the diagonal and values within [0, 1]
- Off-diagonal kernel variance exceeds a floor (concentration check)
- Model names in metrics.json match commitment/protocol.yaml exactly
