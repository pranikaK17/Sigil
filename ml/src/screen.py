"""
Stage 4 -- Screening.  20,531 -> 300 candidates per fold.  (Day 2, member task M2.)

    python ml/src/screen.py

Ranks the cleaned columns by ANOVA F-statistic computed on the TRAINING rows
of each fold, and keeps the top 300. The panel optimiser cannot handle 20,531
binary variables inside our compute budget; 300 it can.

Different folds give slightly DIFFERENT candidate sets. That is correct and
expected. Identical sets across folds would mean the ranking saw test data,
which is leakage. The script prints the overlap so you can see it varying.

Writes artifacts/clean/fold_k/screened.npz  (idx, Xtr, Xca, Xte)

Expect to see: "fold k: 300 candidates" five times.
"""

import numpy as np
from sklearn.feature_selection import f_classif

from common import CLEAN_DIR, SEED, load_manifest, need_file, rel, write_json

N_CANDIDATES = 300


def screen_folds(manifest, clean_root, producer="python ml/src/clean.py"):
    """Rank by ANOVA F on training rows and keep the top 300, per fold.

    Shared by the two gene-expression arms (A and D) so one screening rule
    exists in this repository. Arms B and C never screen: 754 and 120 features
    respectively already fit the panel optimiser.

    Returns the summary dict; the caller writes it.
    """
    kept_sets = []
    per_fold = []

    for k in range(manifest["n_folds"]):
        path = need_file(clean_root / f"fold_{k}" / "data.npz", producer)
        d = np.load(path, allow_pickle=True)
        Xtr, ytr = d["Xtr"], d["ytr"]

        if Xtr.shape[1] < N_CANDIDATES:
            raise SystemExit(f"fold {k}: only {Xtr.shape[1]} columns survived cleaning")

        # F-statistic on training rows only. NaN scores (constant columns that
        # slipped through) are pushed to the bottom rather than silently ranked.
        f_stat, _ = f_classif(Xtr, ytr)
        f_stat = np.nan_to_num(f_stat, nan=-np.inf)
        idx = np.sort(np.argsort(f_stat)[::-1][:N_CANDIDATES])

        # idx is a position in THIS fold's cleaned matrix; orig_idx is the
        # column in the original 20,531. Cleaning drops a different set of
        # constant columns per fold, so only orig_idx / names compare across folds.
        np.savez_compressed(
            clean_root / f"fold_{k}" / "screened.npz",
            idx=idx, orig_idx=d["keep"][idx],
            Xtr=Xtr[:, idx], Xca=d["Xca"][:, idx], Xte=d["Xte"][:, idx],
            feature_names=d["feature_names"][idx],
            seed=SEED,
        )
        kept_sets.append(set(str(n) for n in d["feature_names"][idx]))
        per_fold.append({"fold": k, "n_candidates": int(idx.size),
                         "top_feature": str(d["feature_names"][idx[int(np.argmax(f_stat[idx]))]])})
        print(f"fold {k}: {idx.size} candidates  (best F = {f_stat[idx].max():.1f})")

    # Pairwise overlap, by feature NAME. Expect a large shared core with a
    # varying fringe: the strongest markers survive every fold, the marginal
    # ones move around.
    overlaps = [
        len(a & b)
        for i, a in enumerate(kept_sets)
        for b in kept_sets[i + 1:]
    ]
    print(f"\noverlap between fold candidate sets: {min(overlaps)}-{max(overlaps)} of {N_CANDIDATES}")
    print("Different sets per fold is CORRECT. Identical sets would mean leakage.")

    return {
        "n_candidates": N_CANDIDATES, "method": "anova_f_on_training_rows",
        "seed": SEED, "folds": per_fold,
        "pairwise_overlap_min": int(min(overlaps)), "pairwise_overlap_max": int(max(overlaps)),
    }


def main() -> None:
    summary = screen_folds(load_manifest(), CLEAN_DIR)
    write_json(CLEAN_DIR / "screen_summary.json", summary)
    print(f"OK: wrote {rel(CLEAN_DIR)}/fold_*/screened.npz")


if __name__ == "__main__":
    main()
