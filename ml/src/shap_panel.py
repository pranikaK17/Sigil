"""
Stage 14 -- SHAP attributions on the 12-marker panel.  Every arm on disk.

    python ml/src/shap_panel.py

Answers "why this patient?" rather than "how good is the model?". For each
explained patient it returns a signed contribution per marker: which markers
pushed the prediction toward disease, which pulled it back, and by how much.

WHY THE PANEL MAKES THIS TRACTABLE. SHAP on 20,531 raw genes would be
meaningless to read and expensive to compute. The QUBO already reduced the
problem to 12 named markers, so the explanation has exactly 12 terms and fits
on one screen. That is a real benefit of the selection stage and worth saying.

BACKGROUND FROM TRAINING ROWS ONLY. SHAP explains a prediction relative to a
reference distribution. Drawing that reference from test rows would leak the
test distribution into every explanation. The background is a seeded sample of
TRAINING rows, and nothing else.

MODEL. TreeExplainer on the random forest -- exact, fast, and no sampling
approximation to defend. The panel is shared with every other model, so the
attributions describe the markers, not one model's quirks. For the kernel arms
an exact tree explanation does not exist; that is stated rather than faked with
a slow approximation nobody checks.

Reads  artifacts/panels/*fold_k.json, artifacts/clean/**/fold_k/data.npz
Writes artifacts/shap/fold_k.json          (arm A)
       artifacts/shap/ptbxl_fold_k.json    (arm C)

Expect to see: per fold, the markers ranked by mean |SHAP|, and a handful of
individual patient explanations cached for the UI.
"""

import json

import numpy as np
import shap
from sklearn.ensemble import RandomForestClassifier

from common import (CLEAN_DIR, PANELS_DIR, PARKINSONS_DIR, PTBXL_DIR, SEED, SHAP_DIR, need_file,
                    rel, write_json)

BACKGROUND_ROWS = 100     # training rows forming the reference distribution
EXPLAIN_ROWS = 40         # test patients cached individually for the UI
TRAIN_CAP = 4000          # arm C, matching the kernel's declared cap


def load_fold(arm, k):
    if arm == "A":
        panel_path = PANELS_DIR / f"fold_{k}.json"
        with open(need_file(panel_path, "python ml/src/qubo_select.py")) as fh:
            panel = json.load(fh)
        cols = panel["selected_screened_idx"]
        d = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz",
                              "python ml/src/screen.py"), allow_pickle=True)
        clean = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean.py"), allow_pickle=True)
        Xtr, Xte = d["Xtr"][:, cols], d["Xte"][:, cols]
    elif arm == "B":
        panel_path = PANELS_DIR / f"parkinsons_fold_{k}.json"
        with open(need_file(panel_path, "python ml/src/qubo_select_parkinsons.py")) as fh:
            panel = json.load(fh)
        cols = panel["selected_screened_idx"]
        clean = np.load(need_file(PARKINSONS_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean_parkinsons.py"), allow_pickle=True)
        Xtr, Xte = clean["Xtr"][:, cols], clean["Xte"][:, cols]
    elif arm == "C":
        panel_path = PANELS_DIR / f"ptbxl_fold_{k}.json"
        with open(need_file(panel_path, "python ml/src/qubo_select_ptbxl.py")) as fh:
            panel = json.load(fh)
        cols = panel["selected_screened_idx"]
        clean = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean_ptbxl.py"), allow_pickle=True)
        Xtr, Xte = clean["Xtr"][:, cols], clean["Xte"][:, cols]
    else:
        raise SystemExit(f"unknown arm {arm!r}; expected A, B or C")

    ytr, yte = clean["ytr"], clean["yte"]

    if arm == "C" and len(ytr) > TRAIN_CAP:
        rng = np.random.default_rng(SEED)
        take = []
        for label in np.unique(ytr):
            pool = np.where(ytr == label)[0]
            n_label = max(1, int(round(TRAIN_CAP * len(pool) / len(ytr))))
            take.append(rng.choice(pool, size=min(n_label, len(pool)), replace=False))
        sub = np.sort(np.concatenate(take))
        Xtr, ytr = Xtr[sub], ytr[sub]

    return Xtr, ytr, Xte, yte, panel["selected_names"]


def run_arm(arm, dataset, n_folds, prefix):
    print(f"\nArm {arm} -- {dataset}")
    SHAP_DIR.mkdir(parents=True, exist_ok=True)
    summaries = []

    for k in range(n_folds):
        Xtr, ytr, Xte, yte, names = load_fold(arm, k)

        model = RandomForestClassifier(n_estimators=300, random_state=SEED)
        model.fit(Xtr, ytr)

        rng = np.random.default_rng(SEED + k)
        bg_idx = rng.choice(len(Xtr), min(BACKGROUND_ROWS, len(Xtr)), replace=False)
        background = Xtr[bg_idx]        # TRAINING rows only

        explainer = shap.TreeExplainer(model, data=background,
                                       feature_perturbation="interventional")

        n_explain = min(EXPLAIN_ROWS, len(Xte))
        ex_idx = rng.choice(len(Xte), n_explain, replace=False)
        values = explainer.shap_values(Xte[ex_idx], check_additivity=False)

        # shap returns either a list per class or a 3-D array; take the
        # positive class either way.
        if isinstance(values, list):
            sv = np.asarray(values[1])
        else:
            sv = np.asarray(values)
            if sv.ndim == 3:
                sv = sv[:, :, 1]

        mean_abs = np.abs(sv).mean(axis=0)
        order = np.argsort(mean_abs)[::-1]

        ranking = [{"marker": names[i],
                    "mean_abs_shap": float(mean_abs[i]),
                    "mean_signed_shap": float(sv[:, i].mean())}
                   for i in order]

        patients = []
        for row, idx in enumerate(ex_idx[:EXPLAIN_ROWS]):
            contribs = {names[i]: float(sv[row, i]) for i in range(len(names))}
            patients.append({
                "test_row": int(idx),
                "label": int(yte[idx]),
                "predicted": float(model.predict_proba(Xte[idx:idx + 1])[0, 1]),
                "contributions": contribs,
            })

        payload = {
            "arm": arm, "fold": k,
            "model": "random_forest",
            "explainer": "shap.TreeExplainer (interventional)",
            "background": f"{len(background)} TRAINING rows, seed {SEED + k}",
            "n_markers": len(names),
            "markers": names,
            "ranking": ranking,
            "patients": patients,
            "note": ("The panel is what makes this readable: 12 named markers "
                     "instead of thousands of raw features."),
            "seed": SEED,
        }
        write_json(SHAP_DIR / f"{prefix}fold_{k}.json", payload)

        top = ", ".join(r["marker"] for r in ranking[:3])
        print(f"fold {k}: {n_explain} patients explained, top markers: {top}")
        summaries.append({"fold": k, "top_markers": [r["marker"] for r in ranking[:3]]})

    return summaries


def main() -> None:
    ran = False
    if (CLEAN_DIR / "fold_0" / "screened.npz").exists():
        run_arm("A", "gene expression (TCGA)", 5, "")
        ran = True
    if (PARKINSONS_DIR / "fold_0" / "data.npz").exists():
        run_arm("B", "Parkinson's voice", 5, "parkinsons_")
    if (PTBXL_DIR / "fold_0" / "data.npz").exists():
        run_arm("C", "PTB-XL ECG", 5, "ptbxl_")
        ran = True

    if not ran:
        raise SystemExit("No arm has cleaned folds on disk. Run the cleaning stages.")

    print(f"\nOK: wrote {rel(SHAP_DIR)}/[parkinsons_|ptbxl_]fold_*.json")
    print("The /api/shap/{fold} route serves these to the explanation screen.")


if __name__ == "__main__":
    main()
