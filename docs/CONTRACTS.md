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

## Rules

1. **Additive changes only.** Adding a field is safe; renaming or removing one breaks consumers silently.
2. **Every artifact records its seed and configuration.**
3. **Missing artifact means `{"ready": false}` from the backend** — never a crash, never a fabricated value.
4. **Kernels are cached, never recomputed** by anything downstream.
