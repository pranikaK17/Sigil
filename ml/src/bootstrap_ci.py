"""
Stage 9 -- Bootstrap confidence intervals.  Runs for every arm on disk.

    python ml/src/bootstrap_ci.py

Fills auroc_lo and auroc_hi for every model in every metrics file. Until this
runs, every interval in the project is null and NO comparison between two
models can be reported, because the sealed decision rule is written in terms
of an interval:

    "We claim an advantage ONLY if the 95% confidence interval of the AUROC
     difference excludes zero."   -- commitment/protocol.yaml

WHAT "PAIRED INDICES" MEANS, AND WHY IT MATTERS.
commitment/protocol.yaml specifies `bootstrap_2000_paired_indices`. One set of
2000 resampled patient index vectors is drawn ONCE, with seed 42, and the SAME
vectors are applied to every model. Two models therefore always see the
identical resampled patients.

That is what makes the difference between two models meaningful. If each model
were resampled independently, the spread of the difference would include the
patient-sampling noise twice over, the interval would be far too wide, and a
real difference could be hidden by an artefact of the procedure. Pairing
cancels the shared patient noise and leaves the model difference.

This script writes ONLY auroc_lo and auroc_hi. primary_comparison is written
by significance.py and by nothing else.

Reads  artifacts/results/metrics.json        + preds_*.npz          (arm A)
       artifacts/results/metrics_ptbxl.json  + ptbxl_preds_*.npz    (arm C)
Writes the same metrics files, in place, with the intervals filled.

Expect to see: one line per model with its interval, and a note of how wide it
is. A very wide interval on a small test set is a real finding, not a bug.
"""

import json

import numpy as np
from sklearn.metrics import roc_auc_score

from common import RESULTS_DIR, SEED, rel, write_json

N_BOOTSTRAP = 2000       # sealed in commitment/protocol.yaml
CI_PERCENTILES = (2.5, 97.5)   # a 95% interval

# (metrics file, prediction-file prefix, human label)
ARMS = [
    ("metrics.json", "preds_", "arm A (gene expression)"),
    ("metrics_parkinsons.json", "parkinsons_preds_", "arm B (Parkinson's voice)"),
    ("metrics_ptbxl.json", "ptbxl_preds_", "arm C (PTB-XL ECG)"),
    ("metrics_brca.json", "brca_preds_", "arm D (breast cancer subtype)"),
]


def paired_indices(n, n_boot=N_BOOTSTRAP, seed=SEED):
    """The shared resample index vectors. Drawn once, used by every model.

    Returns an (n_boot, n) integer array. Memory is fine at project scale:
    2000 x 21,799 int32 is about 175 MB, and arm A is far smaller.
    """
    rng = np.random.default_rng(seed)
    return rng.integers(0, n, size=(n_boot, n), dtype=np.int64)


def auroc_interval(y, p, idx):
    """Percentile bootstrap interval for AUROC over the shared resamples.

    A resample that happens to contain only one class has no defined AUROC.
    Those are skipped rather than counted as 0.5, and the number skipped is
    reported so a degenerate case cannot hide.
    """
    scores = []
    skipped = 0
    for row in idx:
        yb = y[row]
        if yb.min() == yb.max():
            skipped += 1
            continue
        scores.append(roc_auc_score(yb, p[row]))
    if not scores:
        raise SystemExit("every bootstrap resample was single-class -- check the labels")
    lo, hi = np.percentile(scores, CI_PERCENTILES)
    return float(lo), float(hi), skipped, len(scores)


def process(metrics_name, prefix, label):
    path = RESULTS_DIR / metrics_name
    if not path.exists():
        print(f"{label}: SKIPPED -- {rel(path)} not found\n")
        return False

    with open(path) as fh:
        metrics = json.load(fh)

    print(f"{label} -- {rel(path)}")

    # Every model must be scored on the identical patient ordering, or the
    # resample indices do not refer to the same patients across models and the
    # pairing is a lie. Checked, not assumed.
    reference = None
    loaded = {}
    for model in metrics["models"]:
        name = model["name"]
        pred_path = RESULTS_DIR / f"{prefix}{name}.npz"
        if not pred_path.exists():
            print(f"  {name:22s} SKIPPED -- {rel(pred_path)} not found")
            continue
        d = np.load(pred_path)
        y, p = d["y"], d["p"]
        if reference is None:
            reference = y
        elif len(y) != len(reference) or not np.array_equal(y, reference):
            raise SystemExit(
                f"{label}: {name} was scored on a different patient ordering "
                f"than the other models. A paired bootstrap over these would "
                f"compare different patients. Re-run the scoring stages.")
        loaded[name] = (y, p)

    if not loaded:
        print("  no prediction files found -- nothing to do\n")
        return False

    idx = paired_indices(len(reference))
    print(f"  {N_BOOTSTRAP} paired resamples of {len(reference)} pooled "
          f"predictions, seed {SEED}")

    for model in metrics["models"]:
        name = model["name"]
        if name not in loaded:
            continue
        y, p = loaded[name]
        lo, hi, skipped, used = auroc_interval(y, p, idx)
        model["auroc_lo"] = lo
        model["auroc_hi"] = hi
        model["auroc_ci_method"] = f"paired percentile bootstrap, {used} resamples"
        note = f" ({skipped} single-class resamples skipped)" if skipped else ""
        print(f"  {name:22s} AUROC {model['auroc']:.4f}  "
              f"95% CI [{lo:.4f}, {hi:.4f}]  width {hi - lo:.4f}{note}")

    metrics["confidence_intervals"] = {
        "method": "bootstrap_2000_paired_indices",
        "n_bootstrap": N_BOOTSTRAP,
        "percentiles": list(CI_PERCENTILES),
        "seed": SEED,
        "paired": True,
        "note": "one set of resample indices, shared by every model, so "
                "differences between models are paired",
    }
    write_json(path, metrics)
    print(f"  OK: intervals written to {rel(path)}\n")
    return True


def main() -> None:
    done = [process(*arm) for arm in ARMS]
    if not any(done):
        raise SystemExit(
            "No metrics file had predictions to interval. Run the scoring "
            "stages first (baselines.py / baselines_ptbxl.py).")
    print("Intervals are filled. significance.py can now write the verdict.")
    print("Nothing here touches primary_comparison -- that is significance.py's job.")


if __name__ == "__main__":
    main()
