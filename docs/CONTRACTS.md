# Artifact Contracts

Modules communicate through files, never by importing one another. This is what allows parallel work. **Agree these shapes on Day 1 and do not change them** — the frontend builds against them using mock data long before real data exists.

## Ownership map

| Path | Written by | Read by | Format |
|---|---|---|---|
| `artifacts/folds/fold_manifest.json` | make_folds | every stage | JSON |
| `artifacts/clean/fold_k/data.npz` | clean | screen, baselines | npz |
| `artifacts/clean/fold_k/screened.npz` | screen | qubo_select, kernel | npz |
| `artifacts/panels/fold_k.json` | qubo_select | kernel, shap, backend | JSON |
| `artifacts/panels/fold_k.npz` | qubo_select | backend (heatmaps) | npz |
| `artifacts/grams/fold_k/pqk.npz` | quantum_kernel | classify, abstention, backend | npz |
| `artifacts/grams/fold_k/theta_trained.npz` | trainable_kernel | backend | npz |
| `artifacts/results/metrics.json` | baselines, bootstrap_ci, significance | backend, deck | JSON |
| `artifacts/results/calibration.json` | calibrate | backend | JSON |
| `artifacts/results/abstention.json` | abstention | backend | JSON |
| `artifacts/results/robustness.json` | noise_test, prevalence, dropout, scaling | backend | JSON |
| `artifacts/results/seal.json` | manual, Day 1 | backend | JSON |
| `artifacts/shap/fold_k.json` | explain_shap | backend | JSON |
| `artifacts/cohort/ptbxl_screening.json` | export_cohort | backend (`/api/screening/cohort`) | JSON |
| `artifacts/results/early_detection.json` | early_detection | backend (`/api/early`) | JSON |
| `commitment/protocol.yaml` | manual, before any experiment | backend, deck | YAML |

## Schemas

### fold_manifest.json
```jsonc
{
  "dataset_id": "uci_401",
  "task": "BRCA_vs_rest",
  "n_samples": 801,
  "n_features": 20531,
  "seed": 42,
  "folds": [
    { "k": 0,
      "train_ids": ["sample_0", "..."],
      "calib_ids": ["sample_9", "..."],
      "test_ids":  ["sample_3", "..."] }
  ]
}
```

### panels/fold_k.json
```jsonc
{
  "fold": 0,
  "selected": [4471, 9982, 331, 12004, 88, 15520, 2091, 7734, 19003, 601, 11120, 4402],
  "selected_names": ["gene_4471", "gene_9982", "..."],
  "stability": { "gene_4471": 20, "gene_9982": 18, "gene_331": 3 },
  "n_input": 20531,
  "n_screened": 300,
  "n_selected": 12
}
```

### results/metrics.json
```jsonc
{
  "task": "BRCA_vs_rest",
  "n_folds": 5,
  "models": [
    { "name": "rbf_svm", "family": "classical",
      "auroc": 0.987, "auroc_lo": 0.976, "auroc_hi": 0.995,
      "auprc": 0.981, "sensitivity": 0.94, "specificity": 0.96,
      "f1": 0.95, "ece": 0.031,
      "train_seconds": 0.8, "infer_ms": 1.2, "energy_kwh": 0.000012 }
  ],
  "primary_comparison": {
    "quantum": "quantum_svm_trained",
    "classical": "rbf_svm",
    "delta_auroc": 0.004,
    "delta_lo": -0.018,
    "delta_hi": 0.027,
    "verdict": "no significant difference"
  }
}
```

`family` is `"classical"` or `"quantum"` — the frontend colours bars by it.

### results/robustness.json
```jsonc
{
  "noise": [{ "damage": 0.0, "classical": 0.987, "quantum": 0.991 }],
  "prevalence": [{ "prevalence": 0.001, "ppv": 0.083 }],
  "operating_point": { "sensitivity": 0.90, "specificity": 0.94 },
  "dropout": [{ "marker": "gene_4471", "auroc_without": 0.951, "drop": 0.036 }],
  "dropout_baseline": 0.987,
  "scaling": [{ "qubits": 4, "seconds": 0.9, "kernel_variance": 0.041 }],
  "label_shuffle_auroc": 0.503
}
```

### results/abstention.json
```jsonc
{
  "sweep": [{ "target": 0.90, "achieved": 0.904, "answered": 142, "total": 160 }],
  "ood_cut": 0.31
}
```

### results/calibration.json
```jsonc
{
  "curve": [{ "predicted": 0.12, "observed": 0.10 }],
  "ece": 0.031,
  "brier": 0.058,
  "tiers": { "low": 412, "moderate": 198, "high": 191 },
  "thresholds": { "low": 0.20, "high": 0.60 }
}
```

### results/seal.json
```jsonc
{ "hash": "a3f5b1c8...", "sealed_on": "2026-09-01", "url": "https://..." }
```

### results/early_detection.json

Secondary and **not sealed** — the payload carries `sealed: false` at the top
level and on both analyses, and every surface must repeat it.

```jsonc
{
  "sealed": false,
  "provenance": "... NON-SEALED ... commitment/protocol.yaml ... commitment_addendum/ ...",
  "reporting_rule": "These two ship together ...",
  "staging": {
    "n_records": 2182, "n_patients": 1967, "n_early": 259, "n_late": 1923,
    "exclusions": { "no_staging_recorded": 16187, "staging_unknown": 3430, "statement": "..." },
    "age_control": { "median_age_early": 69.0, "median_age_late": 68.0, ... },
    "models": [{ "name": "rbf_svm", "mean_auroc_across_folds": 0.6459,
                 "auroc_per_fold": [...], "pooled_auroc_lo": ..., "pooled_auroc_hi": ... }]
  },
  "lead_time": {
    "n_converters": 193, "n_stable": 436, "median_lead_days": 24.0,
    "model": { "auroc": 0.5643, ... }, "age_only": { "auroc": 0.6754 },
    "age_plus_model": { "model_coefficient_lo": -0.055, "model_coefficient_hi": 0.298,
                        "includes_zero": true },
    "verdict": "explained_by_age"        // stops any surface quoting 0.5643 alone
  }
}
```

`models` is sorted best-first; `/early` relies on that order. `age_only` must
stay in the list — a staging number without its age control beside it is not
reportable.

### cohort/ptbxl_screening.json

The frozen demo cohort. **Arm C only**, and the only artifact in this repo that
is CONSTRUCTED rather than measured: the patients are drawn at the sealed 0.20
prevalence, not PTB-XL's own 0.584. The re-weighting changes which patients are
present; it never changes a patient's probability, which still comes from the
fold that held them out. The file must state that about itself — a re-weighted
cohort that does not declare it is a fabricated population.

```jsonc
{
  "arm": "C",
  "model": "quantum_svm_trained",
  "n_patients": 200,
  "cohort_construction": {
    "prevalence": 0.20,                 // from commitment/protocol.yaml
    "prevalence_source": "... sealed ...",
    "source_prevalence": 0.5840,
    "patient_disjoint": true,
    "statement": "..."                  // shown on screen, not buried
  },
  "orientation": { "positive_class": "NORM", "positive_class_is_healthy": true },
  "risk_tiers": { "low": 0.20, "high": 0.60 },
  "abstention": { "sealed_target_coverage": 0.90, "threshold": 0.1308, ... },
  "honesty": { "not_the_best_model": "...", "not_a_screening_population": "..." },
  "orderings": {                        // the screen ranks by these, never re-sorts
    "by_model": [8814, ...],            // answered patients only
    "by_model_including_declined": [...],
    "by_age": [...], "random": [...]
  },
  "reveal_at_capacity": { "capacity": 20, "platform": 12, "age_alone": 8, "random": 4 },
  "patients": [{
    "ecg_id": 8814, "patient_id": 1234, "fold": 3, "age": 60, "sex": "male",
    "p_positive": 0.03,                 // P(NORM) — reconciles with calibration.json
    "p_abnormal": 0.97,                 // 1 - p_positive; what a clinician reads
    "sealed_tier": "low", "clinical_tier": "high",
    "confidence": 0.945, "answered": true,
    "truth_abnormal": true,             // view 1 and 2 must not show this
    "superclasses": "MI",
    "trace_mv": [ /* 250 points, lead II, mV */ ]
  }]
}
```

Every summary field is re-derived from `patients` by `ml/tests/test_cohort.py`.
If `reveal_at_capacity` ever disagrees with the rows it claims to count, that
test fails.

### shap/fold_k.json
```jsonc
{
  "feature_names": ["gene_4471", "..."],
  "mean_abs": [0.31, 0.22],
  "per_patient": [
    { "patient": 0, "values": [0.12, -0.08], "prediction": 0.81 }
  ],
  "note": "Model influence, not biological cause."
}
```

## npz keys

| File | Keys |
|---|---|
| `clean/fold_k/data.npz` | Xtr, Xca, Xte, ytr, yca, yte, keep |
| `clean/fold_k/screened.npz` | idx, Xtr, Xca, Xte |
| `panels/fold_k.npz` | chosen, overlap, strength |
| `grams/fold_k/pqk.npz` | K_tr, K_ca_tr, K_te_tr, c, gamma, seconds |
| `grams/fold_k/theta_trained.npz` | theta, history |
| `results/preds_MODEL.npz` | y, p |
| `results/calibrated_fold_k.npz` | y, p |
| `inference/ptbxl_fold_k/transform.npz` | see the inference bundle below |

## Rules

1. **Additive changes only.** Adding a field is safe; renaming or removing one breaks consumers silently.
2. **Every artifact records its seed and configuration.**
3. **Missing artifact means `{"ready": false}` from the backend** — never a crash, never a fabricated value.
4. **Kernels are cached, never recomputed** by anything downstream.


## The inference bundle — `artifacts/inference/`

Produced by `ml/src/export_inference.py`. Consumed by `ml/src/infer_ptbxl.py`.
**Never opened by `backend/app/`** — the backend crosses a process boundary to
read it (rule 3; see `backend/app/live.py` for why).

This is the only artifact in the project that contains a *fitted model*. Every
other stage recomputes from cached matrices.

### Layout

```
artifacts/inference/
  bundle.json                        metadata, versions, guard results
  calibrator_MODEL.joblib            pooled isotonic, one per exported model
  ptbxl_fold_k/
    transform.npz                    cleaning transform + panel + kernel constants
    quantum_svm_trained.joblib       the sealed headline model
    rbf_svm.joblib                   the sealed classical comparator
    pca12_rbf_svm.joblib             the model that BEATS the quantum arm
    pca12.joblib                     the PCA that feeds it
```

### `transform.npz` keys

| Key | Shape | What it is |
|---|---|---|
| `medians` | (120,) | train-fold medians, for imputation |
| `clip_lo`, `clip_hi` | (121,) | train 1st/99th percentiles. **121, not 120** — `missing_frac` is appended before clipping |
| `keep` | (120,) | surviving column indices after the variance floor |
| `mu`, `sd` | (120,) | train mean/sd for standardisation |
| `panel_idx` | (12,) | the QUBO panel's column indices |
| `panel_names` | (12,) | their names |
| `P_tr` | (4000, 36) | reference projections for the kernel row |
| `gamma`, `c` | scalar | RBF width and the sealed bandwidth (0.2) |
| `theta` | (2, 12, 2) | the trained rotation angles |
| `active_dims` | (36,) | which projection dimensions carry variance |
| `panel_train_median_z` | (12,) | occlusion baseline |
| `panel_train_quantiles` | (12, 101) | training percentile grid per marker |
| `MODEL_support`, `MODEL_dual_coef`, `MODEL_intercept`, `MODEL_probA`, `MODEL_probB`, `MODEL_classes` | varies | **audit copy only.** Inference uses the joblib; these exist so a human can read the fitted numbers |

### The two guards

`export_inference.py` refuses to write unless both hold at **exactly `0.0`**,
not a tolerance:

1. the recomputed cleaning transform reproduces `clean/ptbxl/fold_k/data.npz`;
2. every refitted model reproduces `results/ptbxl_preds_MODEL.npz`.

A stale bundle therefore cannot reach the backend.
`ml/tests/test_live_inference.py` is the second net: it replays raw `.hea`/`.dat`
waveforms end to end and requires the result to match the stored predictions to
`1e-6` (measured 6.35e-08).

### Why joblib, given rule 5

Plain arrays were the first choice and do not work. sklearn stores
`support_vectors_` as shape `(0, 0)` for a precomputed kernel, so a rebuilt
estimator has nothing to index — a reconstruction attempt produced a decision
function wrong by 5.72. And `SVC.predict_proba` is **not**
`sigmoid(A·decision_function + B)`: libsvm runs `sigmoid_predict` then
`multiclass_probability`, and a hand port still differed by 4.7e-3.

joblib round-trips sklearn's own objects and reproduces the stored predictions
at exactly 0.0. The two real objections are answered rather than ignored: the
fitted numbers are **also** written to `transform.npz` as a readable audit copy,
and `bundle.json` records the sklearn/numpy/python versions so a mismatch fails
loudly instead of silently changing the arithmetic.

### Sign

`bundle.json` carries `positive_class: NORM` and
`positive_class_is_healthy: true`. Every probability in this bundle is
**P(normal)**. The clinical number is `1 - p`. See `backend/app/artifacts.py`
and `ml/tests/test_tier_orientation.py`.
