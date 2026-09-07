"""
Arm D screening -- 20,530 genes -> 300 candidates per fold.

    python ml/src/screen_brca.py

Same rule as arm A, imported from screen.py rather than copied: rank by ANOVA
F-statistic on that fold's TRAINING rows, keep the top 300. The panel optimiser
cannot take 20,530 binary variables inside our compute budget; 300 it can.

Different folds give different candidate sets, and that is the point. Identical
sets across folds would mean the ranking had seen test data.

Writes artifacts/clean/brca/fold_k/screened.npz

Expect to see: "fold k: 300 candidates" five times, then a pairwise overlap
well below 300.
"""

import json

from common import BRCA_DIR, MANIFEST_BRCA, need_file, rel, write_json
from screen import screen_folds


def main() -> None:
    with open(need_file(MANIFEST_BRCA, "python ml/src/make_folds.py")) as fh:
        manifest = json.load(fh)

    print("Arm D -- TCGA BRCA PAM50 subtype\n")
    summary = screen_folds(manifest, BRCA_DIR, "python ml/src/clean_brca.py")
    summary["arm"] = "D"
    write_json(BRCA_DIR / "screen_summary.json", summary)

    print(f"OK: wrote {rel(BRCA_DIR)}/fold_*/screened.npz")
    print("    next: python ml/src/qubo_select_brca.py")


if __name__ == "__main__":
    main()
