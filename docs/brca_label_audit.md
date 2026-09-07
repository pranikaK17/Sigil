# Arm D label audit — which breast-cancer label can we defend?

Written by `ml/src/audit_brca_labels.py`. Every number is measured; re-run it to reproduce.

## Why this exists

Arm D was added because arm A saturates — see [arm_a_audit.md](arm_a_audit.md). Replacing one indefensible arm with another would be worse than leaving arm A alone, so every candidate label was measured against the same questions the arm A audit asks.

| Criterion | Why it matters |
|---|---|
| Label not computed from the features | PAM50 subtype calls come from an expression classifier. Predicting them from expression is partly circular — not train/test leakage, but the "ground truth" is an algorithm reading the same numbers the model reads |
| Panel beats the best single gene | Arm A's third failure mode. If one gene matches a 12-marker panel, the QUBO has contributed nothing |
| Materially above chance | A near-chance task makes the panel look useless rather than realistic |
| Models differ | A task everything solves identically cannot rank methods, which is exactly why arm A cannot carry a comparison |

## What we measured

top-12 ANOVA panel refit inside each of 5 CV folds; plain sklearn models, NOT the project pipeline, seed 42.

| Label | Ground truth from | n | pos% | 12-marker AUROC | spread | best 1 gene | verdict |
|---|---|---|---|---|---|---|---|
| PAM50 Luminal A vs Luminal B | PAM50 centroid classifier applied to RNA-seq | 613 | 31% | 0.8981–0.9268 | 0.0288 | 0.9075 | label is computed from the features |
| Histology: ductal vs lobular | pathologist's morphological call down a microscope | 987 | 21% | 0.9365–0.9520 | 0.0155 | 0.9064 | **usable** |
| HER2 status | immunohistochemistry / FISH assay | 766 | 15% | 0.9183–0.9465 | 0.0281 | 0.9383 | one gene matches the panel |
| ER status (negative = positive class) | immunohistochemistry assay | 780 | 23% | 0.9430–0.9574 | 0.0144 | 0.9611 | one gene matches the panel |
| Pathologic stage I/II vs III/IV | pathologic staging at diagnosis | 1073 | 25% | 0.5204–0.5582 | 0.0379 | 0.6032 | one gene matches the panel; near chance at panel size 12 |

## Conclusion

No TCGA BRCA label clears all four criteria outright. PAM50 Luminal A vs B gives the widest model spread and a panel that beats any single gene, but its label is produced by an expression-based classifier, so it is a PANEL-COMPRESSION benchmark -- can 12 genes reproduce a 50-gene clinical call -- and must be described that way, never as independent discovery. Ductal vs lobular is the strongest independently-labelled alternative. ER and HER2 are near-single-gene tasks and stage is near chance at panel size 12.

**This is the honest position and it is worth stating out loud.** TCGA breast cancer does not offer a task that is simultaneously independently labelled, genuinely multivariate, and hard enough to separate methods. Whichever label arm D carries, the limitation that goes with it is named here rather than discovered by a judge.

## Decision — 2026-09-07: parked, not resolved

**Arm D is built, scored, and deliberately not shipped.** Neither path was
taken: it was not reframed as a panel-compression benchmark, and it was not
re-run onto ductal-vs-lobular. With the internal round close, the remaining
effort goes to arms A, B and C, which are finished.

Arm D is **de-listed from the served arms** in `backend/app/artifacts.py` (kept
there as a commented `ARM_D_PARKED` block), so no screen can reach numbers that
no claims test is checking. `docs/verdict.md` carries its section with the
circularity stated above its numbers.

**Nothing about arm D may be claimed.** It has no `commitment_addendum/` entry,
no data card and no row in PITCH.md's registry. Its numbers are logged in
`documentation.md` as a working record only.

To pick this up: choose a label from the table above — ductal-vs-lobular is the
recommendation, and the change is `SUBTYPE_COLUMN` / `NEGATIVE_SUBTYPE` /
`POSITIVE_SUBTYPE` in `ml/src/fetch_brca.py` plus the orientation table in
**both** `ml/src/common.py` and `backend/app/artifacts.py` — then re-run the
thirteen stages, add the addendum entry and re-hash, write the data card with
the licence verbatim, add the registry and CLAIMS rows, and restore the `ARMS`
block. All four are required before the arm is served again.

See [PITCH.md](PITCH.md) for what may and may not be claimed about this arm.
Today, the answer is: nothing.
