"""
Stage 3B -- Cleaning and screening, arm B (Parkinson's voice).

    python ml/src/clean_parkinsons.py

The same four train-only steps as clean.py, then a screen down to 300
candidates so the QUBO selects 12 from the same candidate count as arm A.

WHY THIS ARM NEEDS ITS OWN FILE. 756 recordings from only 252 subjects, three
per person. Everything here therefore runs against a GROUPED fold manifest, and
two recordings of the same speaker must never straddle a split. make_folds.py
already guarantees that; this script simply reads the manifest and never
re-splits.

Reads  artifacts/clean/parkinsons/{X,y,groups}.csv  (run process_parkinsons.py)
       artifacts/folds/fold_manifest_parkinsons.json
Writes artifacts/clean/parkinsons/fold_k/data.npz
       artifacts/clean/parkinsons/clean_summary.json

Expect to see: five fold lines each keeping 300 screened features, then
"0 blanks remaining".
"""

import json

import numpy as np
import pandas as pd

from common import MANIFEST_PARKINSONS, PARKINSONS_DIR, SEED, need_file, rel, write_json

VARIANCE_FLOOR = 1e-8
CLIP_LO, CLIP_HI = 1.0, 99.0
N_SCREEN = 300


def load_arm_b():
    X = pd.read_csv(need_file(PARKINSONS_DIR / "X.csv", "ml/src/process_parkinsons.py"))
    y = pd.read_csv(need_file(PARKINSONS_DIR / "y.csv", "ml/src/process_parkinsons.py"))
    names = list(X.columns)
    return X.to_numpy(dtype=np.float64), y.iloc[:, 0].to_numpy(dtype=int), names


def fold_positions(manifest, n_rows, k):
    """Row positions for fold k.

    make_folds.py labels arm B's rows "row_0" ... "row_755", so the id is
    resolved through that convention rather than parsed as a bare integer.
    Built as an explicit lookup so a manifest written with different ids fails
    loudly here instead of silently selecting the wrong recordings.
    """
    position = {f"row_{i}": i for i in range(n_rows)}
    fold = manifest["folds"][k]
    out = []
    for key in ("train_ids", "calib_ids", "test_ids"):
        missing = [s for s in fold[key] if s not in position]
        if missing:
            raise SystemExit(
                f"arm B fold {k}: {len(missing)} manifest id(s) do not match "
                f"the row_N convention, e.g. {missing[:3]}. The manifest and "
                f"the feature matrix were built from different data.")
        out.append(np.array([position[s] for s in fold[key]]))
    return out


def main() -> None:
    X_raw, y, feature_names = load_arm_b()
    with open(need_file(MANIFEST_PARKINSONS, "python ml/src/make_folds.py")) as fh:
        manifest = json.load(fh)

    print(f"Arm B -- {X_raw.shape[0]} recordings, {X_raw.shape[1]} features, "
          f"{manifest['n_groups']} subjects")
    print(f"  task {manifest['task']}: {int(y.sum())} Parkinson's, "
          f"{int((1 - y).sum())} healthy")

    per_fold = []
    total_imputed = total_clipped = total_dropped = 0

    for k in range(manifest["n_folds"]):
        tr, ca, te = fold_positions(manifest, len(y), k)
        Xtr, Xca, Xte = X_raw[tr].copy(), X_raw[ca].copy(), X_raw[te].copy()

        # 1. missingness column + median imputation from TRAIN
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

        # 2. clip at TRAIN percentiles
        lo = np.percentile(Xtr, CLIP_LO, axis=0)
        hi = np.percentile(Xtr, CLIP_HI, axis=0)
        n_clipped = int(((Xtr < lo) | (Xtr > hi)).sum())
        Xtr, Xca, Xte = (np.clip(p, lo, hi) for p in (Xtr, Xca, Xte))

        # 3. drop near-constant columns judged on TRAIN
        variances = Xtr.var(axis=0)
        keep = np.where(variances > VARIANCE_FLOOR)[0]
        n_dropped = int(Xtr.shape[1] - keep.size)
        Xtr, Xca, Xte = Xtr[:, keep], Xca[:, keep], Xte[:, keep]
        kept_names = [names[i] for i in keep]

        # 4. standardise on TRAIN
        mu, sd = Xtr.mean(axis=0), Xtr.std(axis=0)
        sd[sd == 0] = 1.0
        Xtr, Xca, Xte = ((p - mu) / sd for p in (Xtr, Xca, Xte))

        # 5. screen to N_SCREEN by |point-biserial| with TRAIN labels only
        ytr = y[tr]
        corr = np.abs(np.array([
            np.corrcoef(Xtr[:, j], ytr)[0, 1] if Xtr[:, j].std() > 0 else 0.0
            for j in range(Xtr.shape[1])]))
        corr = np.nan_to_num(corr, nan=0.0)
        order = np.argsort(corr)[::-1][:min(N_SCREEN, Xtr.shape[1])]
        order = np.sort(order)
        Xtr, Xca, Xte = Xtr[:, order], Xca[:, order], Xte[:, order]
        screened_names = [kept_names[i] for i in order]

        blanks = int(sum(np.isnan(p).sum() for p in (Xtr, Xca, Xte)))
        if blanks:
            raise SystemExit(f"fold {k}: {blanks} blanks survived cleaning")

        out_dir = PARKINSONS_DIR / f"fold_{k}"
        out_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            out_dir / "data.npz",
            Xtr=Xtr, Xca=Xca, Xte=Xte,
            ytr=ytr, yca=y[ca], yte=y[te],
            keep=keep, orig_idx=order,
            feature_names=np.array(screened_names),
            seed=SEED,
        )

        print(f"fold {k}: {Xtr.shape[0]} train, {Xca.shape[0]} calib, {Xte.shape[0]} test, "
              f"{Xtr.shape[1]} screened from {len(kept_names)} "
              f"(imputed {n_imputed} · clipped {n_clipped} · dropped {n_dropped})")

        total_imputed += n_imputed; total_clipped += n_clipped; total_dropped += n_dropped
        per_fold.append({"fold": k, "n_train": int(Xtr.shape[0]),
                         "n_calib": int(Xca.shape[0]), "n_test": int(Xte.shape[0]),
                         "n_features_kept": int(len(kept_names)),
                         "n_screened": int(Xtr.shape[1]),
                         "imputed": n_imputed, "clipped": n_clipped,
                         "dropped_constant": n_dropped})

    write_json(PARKINSONS_DIR / "clean_summary.json", {
        "arm": "B", "dataset_id": manifest["dataset_id"], "seed": SEED,
        "clip_percentiles": [CLIP_LO, CLIP_HI], "variance_floor": VARIANCE_FLOOR,
        "screened_to": N_SCREEN,
        "screening": "|point-biserial correlation| with TRAINING labels only",
        "fitted_on": "training rows only",
        "grouped": True, "group_key": manifest["group_key"],
        "folds": per_fold,
        "totals": {"imputed": total_imputed, "clipped": total_clipped,
                   "dropped_constant": total_dropped},
    })
    print(f"\nImputed {total_imputed} · clipped {total_clipped} · dropped {total_dropped}")
    print("0 blanks remaining")
    print(f"OK: wrote {rel(PARKINSONS_DIR)}/fold_*/data.npz and clean_summary.json")


if __name__ == "__main__":
    main()
