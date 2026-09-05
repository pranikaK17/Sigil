"""
Stage 3C -- Cleaning, arm C (PTB-XL ECG).

    python ml/src/clean_ptbxl.py

The arm A cleaner (clean.py) reads the gene-expression matrix and arm A's
manifest, both hardcoded. This is the same four steps against arm C's inputs,
kept as a separate file for the same reason arm B has its own fold code path:
one script per arm is easier for a member to run and impossible to point at
the wrong dataset by accident.

For each fold, in this order:
  1. median imputation, plus a missingness column (PTB-XL has 0 missing, so
     this reports 0 -- it is kept so both arms are treated identically)
  2. clipping at the 1st and 99th percentile
  3. removal of near-zero-variance columns
  4. z-score standardisation

Every statistic is computed on the TRAINING rows of that fold only.

NO SCREENING STAGE. Arm A screens 20,531 features down to 300 candidates
before the QUBO picks 12. Arm C starts with 120, so the QUBO selects 12 of 120
directly and screen.py has no arm C equivalent by design.

Reads  artifacts/clean/ptbxl/features.csv   (run ptbxl_features.py first)
       artifacts/folds/fold_manifest_ptbxl.json  (run make_folds.py first)
Writes artifacts/clean/ptbxl/fold_k/data.npz  (Xtr, Xca, Xte, ytr, yca, yte, keep)
       artifacts/clean/ptbxl/clean_summary.json

Expect to see: five fold lines each keeping 120 features, then
"0 blanks remaining".
"""

import json

import numpy as np
import pandas as pd

from common import MANIFEST_PTBXL, PTBXL_DIR, SEED, need_file, rel, write_json

VARIANCE_FLOOR = 1e-8
CLIP_LO, CLIP_HI = 1.0, 99.0


def load_arm_c():
    """Feature matrix, labels and ecg_ids, aligned and in file order."""
    features_path = need_file(PTBXL_DIR / "features.csv", "ml/src/ptbxl_features.py")
    labels_path = need_file(PTBXL_DIR / "labels.csv", "ml/src/ptbxl_features.py")

    features = pd.read_csv(features_path, index_col=0)
    labels = pd.read_csv(labels_path, index_col=0)

    if len(features) != len(labels):
        raise SystemExit(
            f"arm C: features.csv has {len(features)} rows but labels.csv has "
            f"{len(labels)}. Re-run ml/src/ptbxl_features.py.")
    if not features.index.equals(labels.index):
        raise SystemExit("arm C: features.csv and labels.csv disagree on ecg_id order")

    X = features.to_numpy(dtype=np.float64)
    y = labels["label_norm_vs_rest"].to_numpy(dtype=int)
    ids = [str(i) for i in features.index]
    return X, y, ids, list(features.columns)


def fold_positions(manifest, ids, k):
    """Row positions for fold k. The manifest stores ecg_ids, not positions."""
    position = {sid: i for i, sid in enumerate(ids)}
    fold = manifest["folds"][k]
    out = []
    for key in ("train_ids", "calib_ids", "test_ids"):
        missing = [s for s in fold[key] if s not in position]
        if missing:
            raise SystemExit(
                f"arm C fold {k}: {len(missing)} id(s) in the manifest are not in "
                f"features.csv, e.g. {missing[:5]}. The manifest and the feature "
                f"matrix were built from different data.")
        out.append(np.array([position[s] for s in fold[key]]))
    return out


def main() -> None:
    X_raw, y, ids, feature_names = load_arm_c()

    manifest_path = need_file(MANIFEST_PTBXL, "ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    print(f"Arm C -- {X_raw.shape[0]} recordings, {X_raw.shape[1]} features")
    print(f"  task {manifest['task']}: {int(y.sum())} normal, {int((1 - y).sum())} abnormal")

    per_fold = []
    total_imputed = total_clipped = total_dropped = 0

    for k in range(manifest["n_folds"]):
        tr, ca, te = fold_positions(manifest, ids, k)
        Xtr, Xca, Xte = X_raw[tr].copy(), X_raw[ca].copy(), X_raw[te].copy()

        # --- 1. missingness column + median imputation (medians from train)
        missing_frac = [np.isnan(p).mean(axis=1, keepdims=True) for p in (Xtr, Xca, Xte)]
        medians = np.nan_to_num(np.nanmedian(Xtr, axis=0), nan=0.0)
        n_imputed = 0
        filled = []
        for part in (Xtr, Xca, Xte):
            mask = np.isnan(part)
            n_imputed += int(mask.sum())
            part[mask] = np.take(medians, np.where(mask)[1])
            filled.append(part)
        Xtr, Xca, Xte = filled
        Xtr = np.hstack([Xtr, missing_frac[0]])
        Xca = np.hstack([Xca, missing_frac[1]])
        Xte = np.hstack([Xte, missing_frac[2]])
        names = list(feature_names) + ["missing_frac"]

        # --- 2. clipping at train percentiles
        lo = np.percentile(Xtr, CLIP_LO, axis=0)
        hi = np.percentile(Xtr, CLIP_HI, axis=0)
        n_clipped = int(((Xtr < lo) | (Xtr > hi)).sum())
        Xtr, Xca, Xte = (np.clip(p, lo, hi) for p in (Xtr, Xca, Xte))

        # --- 3. drop near-constant columns, judged on train
        variances = Xtr.var(axis=0)
        keep = np.where(variances > VARIANCE_FLOOR)[0]
        n_dropped = int(Xtr.shape[1] - keep.size)
        Xtr, Xca, Xte = Xtr[:, keep], Xca[:, keep], Xte[:, keep]

        # --- 4. standardise using train mean/std
        mu, sd = Xtr.mean(axis=0), Xtr.std(axis=0)
        sd[sd == 0] = 1.0
        Xtr, Xca, Xte = ((p - mu) / sd for p in (Xtr, Xca, Xte))

        blanks = int(sum(np.isnan(p).sum() for p in (Xtr, Xca, Xte)))
        if blanks:
            raise SystemExit(f"fold {k}: {blanks} blanks survived cleaning -- tell the lead")

        out_dir = PTBXL_DIR / f"fold_{k}"
        out_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            out_dir / "data.npz",
            Xtr=Xtr, Xca=Xca, Xte=Xte,
            ytr=y[tr], yca=y[ca], yte=y[te],
            keep=keep,
            feature_names=np.array([names[i] for i in keep]),
            seed=SEED,
        )

        print(f"fold {k}: {Xtr.shape[0]} train, {Xca.shape[0]} calib, {Xte.shape[0]} test, "
              f"{Xtr.shape[1]} features kept "
              f"(imputed {n_imputed} · clipped {n_clipped} · dropped {n_dropped})")

        total_imputed += n_imputed
        total_clipped += n_clipped
        total_dropped += n_dropped
        per_fold.append({
            "fold": k, "n_train": int(Xtr.shape[0]), "n_calib": int(Xca.shape[0]),
            "n_test": int(Xte.shape[0]), "n_features_kept": int(Xtr.shape[1]),
            "imputed": n_imputed, "clipped": n_clipped, "dropped_constant": n_dropped,
        })

    summary = {
        "arm": "C",
        "dataset_id": manifest["dataset_id"],
        "seed": SEED,
        "clip_percentiles": [CLIP_LO, CLIP_HI],
        "variance_floor": VARIANCE_FLOOR,
        "fitted_on": "training rows only",
        "screening": "none -- 120 features feed the QUBO directly",
        "folds": per_fold,
        "totals": {"imputed": total_imputed, "clipped": total_clipped,
                   "dropped_constant": total_dropped},
    }
    write_json(PTBXL_DIR / "clean_summary.json", summary)

    print(f"\nImputed {total_imputed} · clipped {total_clipped} · "
          f"dropped {total_dropped} constant columns")
    print("0 blanks remaining")
    print(f"OK: wrote {rel(PTBXL_DIR)}/fold_*/data.npz and clean_summary.json")


if __name__ == "__main__":
    main()
