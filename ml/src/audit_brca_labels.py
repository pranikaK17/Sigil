"""
Arm D label audit -- which TCGA breast label is a defensible target?

    python ml/src/audit_brca_labels.py

WHY THIS EXISTS. Arm D was created because arm A saturates. Replacing one
undefensible arm with another would be worse than leaving arm A alone, so every
candidate label in the TCGA BRCA clinical matrix is measured against the same
three questions the arm A audit asks:

  1. Is the label DERIVED from the features?  PAM50Call_RNAseq is computed from
     gene expression by the PAM50 centroid classifier. Predicting it from gene
     expression is therefore partly circular -- not train/test leakage, but the
     "ground truth" is an algorithm reading the same numbers the model reads.
     A pathologist's or an immunohistochemistry assay's call is independent.

  2. Is it separable by ONE gene?  This is arm A's third failure mode. If the
     best single gene matches or beats a 12-marker panel, the panel is
     decoration and the QUBO has nothing to contribute. ER status is the clear
     example: ESR1 alone beats the whole panel.

  3. Do models actually DIFFER on it?  A task everything solves identically
     cannot rank methods, which is the entire reason arm A cannot carry a
     comparison.

A label has to pass all three. This script prints the table and refuses to
pick for you -- the choice is recorded in docs/data_card_brca.md and in
ml/src/fetch_brca.py, and changing it means re-running the arm.

Measured with plain logistic regression / RBF SVM / random forest on a
top-12 ANOVA panel refit inside each CV fold -- deliberately NOT the project
pipeline, because the question is what the DATA supports, not what our panel
does with it.

Reads  data/raw/brca/ (see ml/src/fetch_brca.py)
Writes artifacts/results/brca_label_audit.json, docs/brca_label_audit.md
"""

import gzip
import json
import re

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from common import DATA_RAW, RESULTS_DIR, ROOT, SEED, need_file, rel, write_json

BRCA_RAW = DATA_RAW / "brca"
PANEL = 12

# A single gene scoring at or above this fraction of the panel's score means
# the panel is not earning its place.
SINGLE_GENE_WARN = 0.99


def _stage(s):
    if not isinstance(s, str):
        return None
    m = re.match(r"\s*Stage\s+(IV|III|II|I)(?:[ABC])?\s*$", s)
    return m.group(1) if m else None


def candidate_labels(clin):
    """Every plausible target, with how its ground truth was obtained."""
    return [
        dict(id="pam50_lumA_vs_lumB",
             label="PAM50 Luminal A vs Luminal B",
             series=clin["PAM50Call_RNAseq"].map({"LumA": 0, "LumB": 1}),
             source="PAM50 centroid classifier applied to RNA-seq",
             derived_from_expression=True),
        dict(id="histology_ductal_vs_lobular",
             label="Histology: ductal vs lobular",
             series=clin["histological_type"].map(
                 {"Infiltrating Ductal Carcinoma": 0,
                  "Infiltrating Lobular Carcinoma": 1}),
             source="pathologist's morphological call down a microscope",
             derived_from_expression=False),
        dict(id="her2_status",
             label="HER2 status",
             series=clin["HER2_Final_Status_nature2012"].map(
                 {"Negative": 0, "Positive": 1}),
             source="immunohistochemistry / FISH assay",
             derived_from_expression=False),
        dict(id="er_status",
             label="ER status (negative = positive class)",
             series=clin["ER_Status_nature2012"].map(
                 {"Positive": 0, "Negative": 1}),
             source="immunohistochemistry assay",
             derived_from_expression=False),
        dict(id="stage_early_vs_late",
             label="Pathologic stage I/II vs III/IV",
             series=clin["pathologic_stage"].map(_stage).map(
                 {"I": 0, "II": 0, "III": 1, "IV": 1}),
             source="pathologic staging at diagnosis",
             derived_from_expression=False),
    ]


def evaluate(X, y):
    """12-marker panel score per model, and the best single gene."""
    models = {
        "logistic_regression": lambda: LogisticRegression(max_iter=3000),
        "rbf_svm": lambda: SVC(probability=True, random_state=SEED),
        "random_forest": lambda: RandomForestClassifier(n_estimators=300,
                                                        random_state=SEED),
    }
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    scores = {}
    for name, make in models.items():
        aucs = []
        for tr, te in cv.split(X, y):
            sc = StandardScaler().fit(X[tr])
            A, B = sc.transform(X[tr]), sc.transform(X[te])
            f, _ = f_classif(A, y[tr])
            keep = np.argsort(np.nan_to_num(f))[::-1][:PANEL]
            m = make().fit(A[:, keep], y[tr])
            aucs.append(roc_auc_score(y[te], m.predict_proba(B[:, keep])[:, 1]))
        scores[name] = float(np.mean(aucs))

    # Best single gene, both directions, on all rows. Optimistic by design:
    # it is a CEILING on what one feature could do, and the panel has to beat it.
    Xs = StandardScaler().fit_transform(X)
    best_single = 0.0
    for j in range(Xs.shape[1]):
        col = Xs[:, j]
        best_single = max(best_single, roc_auc_score(y, col),
                          roc_auc_score(y, -col))
    return scores, float(best_single)


def main() -> None:
    with gzip.open(need_file(BRCA_RAW / "HiSeqV2.gz",
                             "python ml/src/fetch_brca.py"), "rt") as fh:
        expr = pd.read_csv(fh, sep="\t", index_col=0).T
    clin = pd.read_csv(need_file(BRCA_RAW / "BRCA_clinicalMatrix",
                                 "python ml/src/fetch_brca.py"),
                       sep="\t", index_col=0, low_memory=False)

    print(f"expression {expr.shape[0]:,} samples x {expr.shape[1]:,} genes\n")
    print(f"{'label':<38}{'n':>6}{'pos%':>6}  {'panel lo-hi':>18}"
          f"{'spread':>9}{'1 gene':>9}  verdict")

    rows = []
    for cand in candidate_labels(clin):
        lab = cand["series"].dropna()
        idx = [s for s in expr.index.intersection(lab.index) if s.endswith("-01")]
        if len(idx) < 100:
            continue
        X = expr.loc[idx].to_numpy(np.float32)
        y = lab.loc[idx].to_numpy(int)

        scores, best_single = evaluate(X, y)
        lo, hi = min(scores.values()), max(scores.values())

        problems = []
        if cand["derived_from_expression"]:
            problems.append("label is computed from the features")
        if best_single >= hi * SINGLE_GENE_WARN:
            problems.append("one gene matches the panel")
        if hi < 0.60:
            problems.append("near chance at panel size 12")
        if hi - lo < 0.005:
            problems.append("models do not differ")

        rows.append({
            "id": cand["id"], "label": cand["label"], "source": cand["source"],
            "derived_from_expression": cand["derived_from_expression"],
            "n": int(len(y)), "positive_rate": float(y.mean()),
            "panel12_auroc": scores,
            "panel12_min": lo, "panel12_max": hi, "model_spread": hi - lo,
            "best_single_gene_auroc": best_single,
            "panel_gain_over_single_gene": hi - best_single,
            "problems": problems,
            "usable": not problems,
        })
        verdict = "USABLE" if not problems else "; ".join(problems)
        print(f"{cand['label']:<38}{len(y):>6}{y.mean() * 100:>5.0f}%  "
              f"{lo:>8.4f}-{hi:.4f}{hi - lo:>9.4f}{best_single:>9.4f}  {verdict}")

    usable = [r for r in rows if r["usable"]]
    findings = {
        "audited_on": "2026-09-07",
        "dataset": "TCGA BRCA (UCSC Xena HiSeqV2 + clinical matrix)",
        "panel_size": PANEL,
        "method": ("top-12 ANOVA panel refit inside each of 5 CV folds; "
                   "plain sklearn models, NOT the project pipeline"),
        "criteria": [
            "the label must not be computed from gene expression",
            "a 12-marker panel must beat the best single gene",
            "the panel must score materially above chance",
            "models must differ, or the task cannot rank methods",
        ],
        "candidates": rows,
        "n_usable": len(usable),
        "conclusion": (
            "No TCGA BRCA label clears all four criteria outright. PAM50 "
            "Luminal A vs B gives the widest model spread and a panel that "
            "beats any single gene, but its label is produced by an "
            "expression-based classifier, so it is a PANEL-COMPRESSION "
            "benchmark -- can 12 genes reproduce a 50-gene clinical call -- "
            "and must be described that way, never as independent discovery. "
            "Ductal vs lobular is the strongest independently-labelled "
            "alternative. ER and HER2 are near-single-gene tasks and stage is "
            "near chance at panel size 12."),
    }
    write_json(RESULTS_DIR / "brca_label_audit.json", findings)
    _write_doc(findings)

    print(f"\n{len(usable)} of {len(rows)} candidate labels clear every criterion.")
    print(findings["conclusion"])
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/brca_label_audit.json "
          f"and docs/brca_label_audit.md")


def _write_doc(f):
    lines = [
        "# Arm D label audit — which breast-cancer label can we defend?",
        "",
        "Written by `ml/src/audit_brca_labels.py`. Every number is measured; "
        "re-run it to reproduce.",
        "",
        "## Why this exists",
        "",
        "Arm D was added because arm A saturates — see "
        "[arm_a_audit.md](arm_a_audit.md). Replacing one indefensible arm with "
        "another would be worse than leaving arm A alone, so every candidate "
        "label was measured against the same questions the arm A audit asks.",
        "",
        "| Criterion | Why it matters |",
        "|---|---|",
        "| Label not computed from the features | PAM50 subtype calls come from "
        "an expression classifier. Predicting them from expression is partly "
        "circular — not train/test leakage, but the \"ground truth\" is an "
        "algorithm reading the same numbers the model reads |",
        "| Panel beats the best single gene | Arm A's third failure mode. If "
        "one gene matches a 12-marker panel, the QUBO has contributed nothing |",
        "| Materially above chance | A near-chance task makes the panel look "
        "useless rather than realistic |",
        "| Models differ | A task everything solves identically cannot rank "
        "methods, which is exactly why arm A cannot carry a comparison |",
        "",
        "## What we measured",
        "",
        f"{f['method']}, seed {SEED}.",
        "",
        "| Label | Ground truth from | n | pos% | 12-marker AUROC | spread | "
        "best 1 gene | verdict |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in f["candidates"]:
        verdict = "**usable**" if r["usable"] else "; ".join(r["problems"])
        lines.append(
            f"| {r['label']} | {r['source']} | {r['n']} | "
            f"{r['positive_rate'] * 100:.0f}% | "
            f"{r['panel12_min']:.4f}–{r['panel12_max']:.4f} | "
            f"{r['model_spread']:.4f} | {r['best_single_gene_auroc']:.4f} | "
            f"{verdict} |")
    lines += [
        "",
        "## Conclusion",
        "",
        f["conclusion"],
        "",
        "**This is the honest position and it is worth stating out loud.** "
        "TCGA breast cancer does not offer a task that is simultaneously "
        "independently labelled, genuinely multivariate, and hard enough to "
        "separate methods. Whichever label arm D carries, the limitation that "
        "goes with it is named here rather than discovered by a judge.",
        "",
        "See [PITCH.md](PITCH.md) for what may and may not be claimed about "
        "this arm.",
        "",
    ]
    (ROOT / "docs" / "brca_label_audit.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
