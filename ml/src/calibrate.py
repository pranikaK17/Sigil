"""
Stage 11 -- Probability calibration and risk tiers.  Runs for every arm on disk.

    python ml/src/calibrate.py

An AUROC says the ranking is good. It says NOTHING about whether a score of
0.80 means "80% of these patients are positive". Calibration is what makes a
number on the screen a probability a clinician could act on, and it is the
difference between a ranking demo and a decision-support tool.

FITTED ON THE CALIBRATION SPLIT, NEVER ON TEST. Every fold carries a third
block that exists only for this. baselines*.py and quantum_svm*.py cache their
calibration-split predictions as calibrated_input_MODEL.npz; this script fits
the calibrator on those and applies it to the test predictions it has never
seen. Fitting a calibrator on test rows would make the reported ECE a
measurement of itself.

METHOD. Isotonic regression, which is non-parametric and cannot impose a
sigmoid shape the data does not have. It needs a reasonable number of
calibration rows -- with fewer than MIN_ISOTONIC it falls back to Platt
scaling (a fitted logistic), and says which it used.

RISK TIERS ARE SEALED. commitment/protocol.yaml fixes them at low < 0.20 and
high > 0.60. They are read from the seal, not typed here, and must not be
retuned to make a demo look tidier.

Reads  artifacts/results/metrics*.json
       artifacts/results/[ptbxl_]calibrated_input_MODEL.npz
       artifacts/results/[ptbxl_]preds_MODEL.npz
       commitment/protocol.yaml
Writes artifacts/results/calibration.json
       artifacts/results/[ptbxl_]calibrated_MODEL.npz  (calibrated test scores)

Expect to see: ECE before and after per model. After should be lower. If it is
not, say so -- isotonic can overfit a small calibration split, and that is a
real finding about the split size, not a bug to bury.
"""

import json

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from common import (COMMITMENT, RESULTS_DIR, SEED, expected_calibration_error,
                    rel, write_json)

MIN_ISOTONIC = 200      # below this, isotonic overfits; use Platt instead
N_RELIABILITY_BINS = 10

ARMS = [
    ("metrics.json", "", "A", "gene expression (TCGA)"),
    ("metrics_parkinsons.json", "parkinsons_", "B", "Parkinson's voice"),
    ("metrics_ptbxl.json", "ptbxl_", "C", "PTB-XL ECG"),
    ("metrics_brca.json", "brca_", "D", "breast cancer subtype (TCGA)"),
]


def sealed_tiers():
    """Risk tier thresholds, read from the seal rather than hardcoded."""
    text = (COMMITMENT / "protocol.yaml").read_text()
    for line in text.splitlines():
        if line.strip().startswith("risk_tiers:"):
            body = line.split(":", 1)[1]
            low = float(body.split("low:")[1].split(",")[0].strip())
            high = float(body.split("high:")[1].split("}")[0].strip())
            return low, high
    raise SystemExit("could not read risk_tiers from commitment/protocol.yaml")


def fit_calibrator(p_cal, y_cal):
    """Isotonic where there is enough data, Platt where there is not."""
    if len(y_cal) >= MIN_ISOTONIC:
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        iso.fit(p_cal, y_cal)
        return iso.predict, "isotonic"
    lr = LogisticRegression(random_state=SEED)
    lr.fit(np.asarray(p_cal).reshape(-1, 1), y_cal)
    return (lambda p: lr.predict_proba(np.asarray(p).reshape(-1, 1))[:, 1]), "platt"


def reliability(y, p, n_bins=N_RELIABILITY_BINS):
    """Observed frequency against predicted probability, for the curve."""
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    out = []
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        m = (p >= lo) & (p < hi) if i < n_bins - 1 else (p >= lo) & (p <= hi)
        if not m.any():
            out.append({"bin_lo": float(lo), "bin_hi": float(hi),
                        "n": 0, "predicted": None, "observed": None})
            continue
        out.append({"bin_lo": float(lo), "bin_hi": float(hi),
                    "n": int(m.sum()),
                    "predicted": float(p[m].mean()),
                    "observed": float(y[m].mean())})
    return out


def tier_counts(y, p, low, high):
    """How the cohort lands across the sealed tiers, and the rate in each."""
    bands = {
        "low":    p < low,
        "medium": (p >= low) & (p <= high),
        "high":   p > high,
    }
    out = {}
    for name, m in bands.items():
        out[name] = {
            "n": int(m.sum()),
            "share": float(m.mean()),
            "observed_positive_rate": float(y[m].mean()) if m.any() else None,
        }
    return out


def process(metrics_name, prefix, arm, dataset, low, high):
    path = RESULTS_DIR / metrics_name
    if not path.exists():
        return None
    with open(path) as fh:
        metrics = json.load(fh)

    print(f"\nArm {arm} -- {dataset}")
    rows = []

    for model in metrics.get("models", []):
        name = model["name"]
        cal_path = RESULTS_DIR / f"{prefix}calibrated_input_{name}.npz"
        test_path = RESULTS_DIR / f"{prefix}preds_{name}.npz"
        if not cal_path.exists() or not test_path.exists():
            continue

        c = np.load(cal_path)
        t = np.load(test_path)
        y_cal, p_cal = c["y"], c["p"]
        y_te, p_te = t["y"], t["p"]

        apply_cal, method = fit_calibrator(p_cal, y_cal)
        p_cal_te = np.clip(apply_cal(p_te), 0.0, 1.0)

        ece_before = expected_calibration_error(y_te, p_te)
        ece_after = expected_calibration_error(y_te, p_cal_te)

        np.savez_compressed(RESULTS_DIR / f"{prefix}calibrated_{name}.npz",
                            y=y_te, p=p_cal_te, p_raw=p_te,
                            fold=t["fold"], method=method, seed=SEED)

        row = {
            "model": name,
            "family": model.get("family"),
            "method": method,
            "n_calibration_rows": int(len(y_cal)),
            "ece_before": float(ece_before),
            "ece_after": float(ece_after),
            "ece_improved": bool(ece_after < ece_before),
            "reliability_before": reliability(y_te, p_te),
            "reliability_after": reliability(y_te, p_cal_te),
            "tiers": tier_counts(y_te, p_cal_te, low, high),
        }
        rows.append(row)

        arrow = "improved" if row["ece_improved"] else "WORSE"
        print(f"  {name:22s} ECE {ece_before:.4f} -> {ece_after:.4f}  "
              f"({method}, {arrow})")

    if not rows:
        print("  no cached calibration-split predictions -- re-run the scoring stages")
    return {"arm": arm, "dataset": dataset, "models": rows}


def main() -> None:
    low, high = sealed_tiers()
    print(f"Sealed risk tiers: low < {low}, high > {high} "
          f"(from commitment/protocol.yaml -- do not retune)")

    arms = [x for x in (process(m, p, a, d, low, high) for m, p, a, d in ARMS) if x]
    if not any(a["models"] for a in arms):
        raise SystemExit(
            "Nothing to calibrate. Re-run baselines.py / baselines_ptbxl.py and "
            "quantum_svm*.py -- they cache the calibration-split predictions "
            "this stage needs.")

    write_json(RESULTS_DIR / "calibration.json", {
        "risk_tiers": {"low": low, "high": high},
        "tiers_source": "commitment/protocol.yaml (sealed)",
        "fitted_on": "calibration split only, never test",
        "isotonic_min_rows": MIN_ISOTONIC,
        "reliability_bins": N_RELIABILITY_BINS,
        "seed": SEED,
        "arms": arms,
    })
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/calibration.json")
    print("abstain.py can now run -- it needs calibrated probabilities.")


if __name__ == "__main__":
    main()
