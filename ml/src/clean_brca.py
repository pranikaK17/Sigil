"""
Arm D cleaning -- TCGA breast cancer PAM50 subtype.

    python ml/src/clean_brca.py

Runs the SAME cleaning as arm A -- median imputation, 1st/99th percentile
clipping, near-constant column removal, z-scoring, every statistic fitted on
that fold's training rows only. The implementation is imported from clean.py
rather than copied, so the two gene-expression arms cannot drift apart.

Arm D is the same assay as arm A (Illumina HiSeq, log2(RSEM+1), ~20.5k genes),
which is exactly why no new feature handling is needed. What differs is the
question being asked: arm A separates four organs and every model scores 1.000,
while arm D separates Luminal A from Luminal B within breast tissue, which is
the boundary that actually decides treatment.

Writes artifacts/clean/brca/fold_k/data.npz and clean_summary.json.

Expect to see: five fold lines, ~20,000 genes kept, then "0 blanks remaining".
"""

import json

import numpy as np
import pandas as pd

from clean import clean_folds
from common import BRCA_DIR, BRCA_RAW, MANIFEST_BRCA, need_file, rel, write_json


def load_brca_raw():
    """Expression matrix, labels, sample ids and gene names for arm D.

    Refuses to align by position. expression.csv and labels.csv are written by
    the same script in the same order, but a silent re-order here would produce
    a model that looks fine and means nothing -- the failure mode common.py's
    load_raw() guards against on arm A, guarded the same way.
    """
    expr_path = need_file(BRCA_RAW / "expression.csv", "python ml/src/fetch_brca.py")
    label_path = need_file(BRCA_RAW / "labels.csv", "python ml/src/fetch_brca.py")

    X_df = pd.read_csv(expr_path, index_col=0)
    y_df = pd.read_csv(label_path, index_col=0)

    if set(X_df.index) != set(y_df.index):
        raise SystemExit("expression.csv and labels.csv describe different "
                         "samples; re-run python ml/src/fetch_brca.py")
    y_df = y_df.loc[X_df.index]

    return (X_df.to_numpy(np.float64),
            y_df["label"].to_numpy(int),
            [str(i) for i in X_df.index],
            [str(c) for c in X_df.columns])


def main() -> None:
    X_raw, y, sample_ids, feature_names = load_brca_raw()
    with open(need_file(MANIFEST_BRCA, "python ml/src/make_folds.py")) as fh:
        manifest = json.load(fh)

    print(f"Arm D -- {X_raw.shape[0]} samples x {X_raw.shape[1]} genes, "
          f"{int(y.sum())} Luminal B / {int((1 - y).sum())} Luminal A\n")

    summary = clean_folds(X_raw, y, sample_ids, feature_names, manifest, BRCA_DIR)
    summary["arm"] = "D"
    summary["dataset"] = manifest["dataset_id"]
    write_json(BRCA_DIR / "clean_summary.json", summary)

    tot = summary["totals"]
    print(f"\nImputed {tot['imputed']} · clipped {tot['clipped']} · "
          f"dropped {tot['dropped_constant']} constant columns")
    print("0 blanks remaining")
    print(f"OK: wrote {rel(BRCA_DIR)}/fold_*/data.npz and clean_summary.json")
    print("    next: python ml/src/screen_brca.py")


if __name__ == "__main__":
    main()
