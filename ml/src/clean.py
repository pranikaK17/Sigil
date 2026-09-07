"""
Stage 3 -- Cleaning.  (Day 2, member task M1.)

    python ml/src/clean.py

For each fold, in this order:
  1. median imputation, plus one extra column recording each patient's
     missingness fraction (missingness is sometimes informative)
  2. clipping at the 1st and 99th percentile (kills absurd outliers)
  3. removal of near-zero-variance columns (they carry no signal)
  4. z-score standardisation

Every statistic -- the medians, the percentiles, the variances, the means
and standard deviations -- is computed on the TRAINING rows of that fold
only, then applied unchanged to calibration and test. That is the whole
point of doing this per fold instead of once up front.

Writes artifacts/clean/fold_k/data.npz  (Xtr, Xca, Xte, ytr, yca, yte, keep)
and artifacts/clean/clean_summary.json for the Data Quality panel.

Expect to see: one line per fold, then "0 blanks remaining" at the end.
"""

import numpy as np

from common import CLEAN_DIR, SEED, fold_indices, load_manifest, load_raw, rel, write_json

VARIANCE_FLOOR = 1e-8  # below this a column is effectively constant
CLIP_LO, CLIP_HI = 1.0, 99.0


def clean_folds(X_raw, y, sample_ids, feature_names, manifest, out_root):
    """The cleaning itself. Shared by every arm so the arms cannot drift.

    Arm D (TCGA breast subtype) is gene expression on the same platform as
    arm A, so it needs no new feature handling -- only a different loader and
    a different output directory. Keeping ONE implementation here is the same
    rule qubo_select.py follows for the QUBO objective: a second copy is a
    second thing to keep in step, and this repo has already been bitten three
    times by two copies of one fact.

    Returns the summary dict; the caller writes it.
    """
    per_fold = []
    total_imputed = total_clipped = total_dropped = 0

    for k in range(manifest["n_folds"]):
        tr, ca, te = fold_indices(manifest, sample_ids, k)

        Xtr, Xca, Xte = X_raw[tr].copy(), X_raw[ca].copy(), X_raw[te].copy()

        # --- 1. missingness column + median imputation (medians from train)
        missing_frac = [np.isnan(part).mean(axis=1, keepdims=True) for part in (Xtr, Xca, Xte)]
        medians = np.nanmedian(Xtr, axis=0)
        medians = np.nan_to_num(medians, nan=0.0)  # column entirely NaN in train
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
        mu = Xtr.mean(axis=0)
        sd = Xtr.std(axis=0)
        sd[sd == 0] = 1.0
        Xtr, Xca, Xte = ((p - mu) / sd for p in (Xtr, Xca, Xte))

        blanks = int(sum(np.isnan(p).sum() for p in (Xtr, Xca, Xte)))
        if blanks:
            raise SystemExit(f"fold {k}: {blanks} blanks survived cleaning -- stop and tell the lead")

        out_dir = out_root / f"fold_{k}"
        out_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            out_dir / "data.npz",
            Xtr=Xtr, Xca=Xca, Xte=Xte,
            ytr=y[tr], yca=y[ca], yte=y[te],
            keep=keep,
            feature_names=np.array([names[i] for i in keep]),
            seed=SEED,
        )

        print(f"fold {k}: {Xtr.shape[0]} train, {Xtr.shape[1]} features kept "
              f"(imputed {n_imputed} · clipped {n_clipped} · dropped {n_dropped})")

        total_imputed += n_imputed
        total_clipped += n_clipped
        total_dropped += n_dropped
        per_fold.append({
            "fold": k, "n_train": int(Xtr.shape[0]), "n_calib": int(Xca.shape[0]),
            "n_test": int(Xte.shape[0]), "n_features_kept": int(Xtr.shape[1]),
            "imputed": n_imputed, "clipped": n_clipped, "dropped_constant": n_dropped,
        })

    return {
        "seed": SEED,
        "clip_percentiles": [CLIP_LO, CLIP_HI],
        "variance_floor": VARIANCE_FLOOR,
        "fitted_on": "training rows only",
        "folds": per_fold,
        "totals": {"imputed": total_imputed, "clipped": total_clipped,
                   "dropped_constant": total_dropped},
    }


def main() -> None:
    X_raw, y, sample_ids, feature_names = load_raw()
    manifest = load_manifest()
    summary = clean_folds(X_raw, y, sample_ids, feature_names, manifest, CLEAN_DIR)
    write_json(CLEAN_DIR / "clean_summary.json", summary)

    tot = summary["totals"]
    print(f"\nImputed {tot['imputed']} · clipped {tot['clipped']} · "
          f"dropped {tot['dropped_constant']} constant columns")
    print("0 blanks remaining")
    print(f"OK: wrote {rel(CLEAN_DIR)}/fold_*/data.npz and clean_summary.json")


if __name__ == "__main__":
    main()
