"""
Stage 12 -- Abstention with coverage validation.  Runs for every arm on disk.

    python ml/src/abstain.py

A model that says "I don't know" on the cases it would get wrong is worth more
in a clinic than one that guesses confidently. This stage decides WHEN to
abstain, and then proves the mechanism actually delivers the coverage it
promises.

THE EVIDENCE THAT MATTERS IS THE DIAGONAL. For each requested coverage we
choose a confidence threshold, then measure the coverage actually achieved on
test. Requested plotted against achieved should sit on the diagonal. A
mechanism that promises to answer 90% of cases and answers 60% is not a safety
feature, it is a broken one, and the only way to know is to plot it.

THRESHOLDS ARE CHOSEN ON THE CALIBRATION SPLIT. Picking the threshold on test
would guarantee the diagonal by construction and prove nothing. The quantile
is taken from calibration-split confidences and applied unchanged to test, so
the gap between requested and achieved is a real generalisation gap.

CONFIDENCE is distance from the decision boundary, |2p - 1| on the CALIBRATED
probability -- 0 at p = 0.5, 1 at a confident 0 or 1. Calibrated, because an
uncalibrated 0.9 and a calibrated 0.9 are different claims.

ALWAYS REPORTED TOGETHER: accuracy and the abstention rate. Accuracy on the
answered subset alone is a number that can be driven to 1.0 by refusing to
answer, and quoting it without the coverage beside it is the standard way to
mislead with an abstaining model.

Reads  artifacts/results/calibration.json (run calibrate.py first)
       artifacts/results/[ptbxl_]calibrated_MODEL.npz
       artifacts/results/[ptbxl_]calibrated_input_MODEL.npz
       commitment/protocol.yaml  (sealed abstention_target)
Writes artifacts/results/abstention.json

Expect to see: a sweep table per model, and the gap between requested and
achieved coverage at the sealed target. Small gaps are the result; large ones
are a finding to report, not to tune away.
"""

import json

import numpy as np
from sklearn.metrics import accuracy_score, roc_auc_score

from common import COMMITMENT, RESULTS_DIR, SEED, rel, write_json

COVERAGE_SWEEP = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.00]

ARMS = [
    ("metrics.json", "", "A", "gene expression (TCGA)"),
    ("metrics_parkinsons.json", "parkinsons_", "B", "Parkinson's voice"),
    ("metrics_ptbxl.json", "ptbxl_", "C", "PTB-XL ECG"),
    ("metrics_brca.json", "brca_", "D", "breast cancer subtype (TCGA)"),
]


def sealed_target():
    text = (COMMITMENT / "protocol.yaml").read_text()
    for line in text.splitlines():
        if line.strip().startswith("abstention_target:"):
            return float(line.split(":", 1)[1].strip())
    raise SystemExit("could not read abstention_target from commitment/protocol.yaml")


def confidence(p):
    """Distance from the decision boundary. 0 at p=0.5, 1 at a confident call."""
    return np.abs(2.0 * np.asarray(p) - 1.0)


def sweep(y_cal, p_cal, y_te, p_te):
    """For each requested coverage: threshold from calibration, measure on test."""
    conf_cal = confidence(p_cal)
    conf_te = confidence(p_te)
    rows = []

    for target in COVERAGE_SWEEP:
        if target >= 1.0:
            threshold = -np.inf          # answer everything
        else:
            # Answer the most confident `target` share -> cut at the (1-target)
            # quantile of CALIBRATION confidences.
            threshold = float(np.quantile(conf_cal, 1.0 - target))

        answered = conf_te >= threshold
        achieved = float(answered.mean())

        if answered.sum() == 0:
            rows.append({"requested_coverage": target, "achieved_coverage": 0.0,
                         "threshold": float(threshold), "n_answered": 0,
                         "accuracy": None, "auroc": None, "abstention_rate": 1.0})
            continue

        y_a, p_a = y_te[answered], p_te[answered]
        acc = float(accuracy_score(y_a, (p_a >= 0.5).astype(int)))
        try:
            auc = float(roc_auc_score(y_a, p_a)) if len(np.unique(y_a)) > 1 else None
        except ValueError:
            auc = None

        rows.append({
            "requested_coverage": target,
            "achieved_coverage": achieved,
            "coverage_gap": achieved - target,
            "threshold": float(threshold),
            "n_answered": int(answered.sum()),
            "n_total": int(len(y_te)),
            # Reported as a pair, always.
            "accuracy": acc,
            "abstention_rate": float(1.0 - achieved),
            "auroc": auc,
        })
    return rows


def process(metrics_name, prefix, arm, dataset, target):
    path = RESULTS_DIR / metrics_name
    if not path.exists():
        return None
    with open(path) as fh:
        metrics = json.load(fh)

    print(f"\nArm {arm} -- {dataset}")
    out = []

    for model in metrics.get("models", []):
        name = model["name"]
        te_path = RESULTS_DIR / f"{prefix}calibrated_{name}.npz"
        ca_path = RESULTS_DIR / f"{prefix}calibrated_input_{name}.npz"
        if not te_path.exists() or not ca_path.exists():
            continue

        te = np.load(te_path)
        ca = np.load(ca_path)
        rows = sweep(ca["y"], ca["p"], te["y"], te["p"])

        at_target = next((r for r in rows
                          if abs(r["requested_coverage"] - target) < 1e-9), None)
        out.append({"model": name, "family": model.get("family"),
                    "sweep": rows, "at_sealed_target": at_target})

        if at_target and at_target["accuracy"] is not None:
            print(f"  {name:22s} at {target:.0%} requested -> "
                  f"{at_target['achieved_coverage']:.1%} achieved "
                  f"(gap {at_target['coverage_gap']:+.3f}), "
                  f"accuracy {at_target['accuracy']:.4f} "
                  f"abstaining {at_target['abstention_rate']:.1%}")

    if not out:
        print("  no calibrated predictions -- run calibrate.py first")
    return {"arm": arm, "dataset": dataset, "models": out}


def main() -> None:
    target = sealed_target()
    print(f"Sealed abstention target: {target:.0%} coverage "
          f"(from commitment/protocol.yaml)")
    print("Thresholds are chosen on the calibration split and applied to test, "
          "so the coverage gap is real.")

    arms = [x for x in (process(m, p, a, d, target) for m, p, a, d in ARMS) if x]
    if not any(a["models"] for a in arms):
        raise SystemExit("Nothing to sweep. Run calibrate.py first.")

    gaps = [abs(m["at_sealed_target"]["coverage_gap"])
            for a in arms for m in a["models"]
            if m["at_sealed_target"] and m["at_sealed_target"].get("coverage_gap") is not None]

    write_json(RESULTS_DIR / "abstention.json", {
        "sealed_target": target,
        "coverage_sweep": COVERAGE_SWEEP,
        "confidence": "|2p - 1| on the calibrated probability",
        "threshold_fitted_on": "calibration split only",
        "worst_coverage_gap": float(max(gaps)) if gaps else None,
        "mean_coverage_gap": float(np.mean(gaps)) if gaps else None,
        "reporting_rule": "accuracy is never quoted without the abstention rate",
        "seed": SEED,
        "arms": arms,
    })
    if gaps:
        print(f"\nworst |requested - achieved| across all models: {max(gaps):.3f}")
    print(f"OK: wrote {rel(RESULTS_DIR)}/abstention.json")


if __name__ == "__main__":
    main()
