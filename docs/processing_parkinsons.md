# Arm B — Parkinson's Dataset Processing Specification

## 1. Overview
The processing stage prepares the UCI 470 Parkinson's Disease Classification speech features dataset for downstream grouped cross-validation, feature screening, and hybrid quantum-classical modeling.

- **Source Input:** `data/raw/parkinsons/pd_speech_features.csv` (unmodified, gitignored)
- **Processing Script:** `ml/src/process_parkinsons.py`
- **Unit Test Suite:** `ml/tests/test_process_parkinsons.py`

---

## 2. Header and Structure Parsing
- **Row 0 (Line 1):** Decorative feature group header (e.g., `,,Baseline Features,,,,,,,`) — skipped; the real header is read using `header=1`.
- **Row 1 (Line 2):** Real feature column names — 755 total columns (`id`, `gender`, 752 voice measurements, `class`).
- **Rows 2–757 (Lines 3–758 when counting the decorative row):** 756 patient voice recording rows (252 unique subjects × 3 recordings each).

---

## 3. Output Contract & Files Produced

All processed outputs are saved to `artifacts/clean/parkinsons/`:

| Output File | Shape / Format | Description |
| :--- | :---: | :--- |
| `X.csv` | 756 × 753 | Feature matrix of numeric predictors. Excludes `id` and `class`. |
| `y.csv` | 756 × 1 | Target labels: `1` = Parkinson's (564 rows), `0` = Healthy (192 rows). |
| `groups.csv` | 756 × 1 | Group identifier `id` for each recording (252 subjects, 3 rows each). |
| `feature_names.json` | JSON list (753) | Exact ordered list of predictor names matching columns of `X.csv`. |
| `processing_summary.json` | JSON report | Measured summary report of counts and metrics (no hardcoded booleans). |

---

## 4. Key Rules Enforced

1. **`id` Isolation:** The `id` column is strictly an identifier and must never be fed to machine learning models. It is stored separately in `groups.csv` for grouped splitting.
2. **Safe `id` Validation:** The script validates that the `id` value is non-null and non-empty *before* invoking `int(value)`, cleanly reporting missing IDs rather than crashing on conversion.
3. **Leakage Prevention:** Cross-validation folds must be grouped by `id`. Random row splitting would place recordings of the same voice into both train and test sets.
4. **No Missing Values:** All 756 rows and 753 columns have complete numeric values (0 missing, 0 non-numeric).
5. **Binary Target:** Strictly binary classification (positive class = 1 for Parkinson's disease).
