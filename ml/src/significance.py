"""
Stage 10 -- The verdict.  Runs for every arm on disk.

    python ml/src/significance.py

Applies the sealed decision rule, verbatim:

    "We claim an advantage ONLY if the 95% confidence interval of the AUROC
     difference excludes zero. Otherwise we report no significant difference."
                                          -- commitment/protocol.yaml

The difference is resampled with the SAME paired indices bootstrap_ci.py used
(seed 42, 2000 resamples), so the two models always see the identical
resampled patients and the shared patient noise cancels. An unpaired test here
would widen the interval with noise that belongs to both arms equally.

THE PROTOCOL DEVIATION THIS SCRIPT REFUSES TO HIDE.
The seal names `quantum_svm_trained` as the quantum side of the comparison.
That model needs a trainable circuit, which was cut. This script does NOT
quietly substitute quantum_svm_fixed under the sealed name -- that would be
reporting a number the seal does not describe. Instead it:

  * records that the sealed comparison COULD NOT BE COMPUTED, and why;
  * additionally reports the nearest honest comparison that CAN be computed
    (quantum_svm_fixed vs the same classical model), clearly labelled as a
    substitution and not as the sealed test.

Both go into docs/verdict.md and both belong on the slide. A null result is a
valid finding; a result computed against a different model than the one sealed
is not the sealed result, and saying so is the entire point of sealing.

Reads  artifacts/results/metrics.json        + preds_*.npz          (arm A)
       artifacts/results/metrics_ptbxl.json  + ptbxl_preds_*.npz    (arm C)
       commitment/protocol.yaml
Writes the metrics files (primary_comparison only) and docs/verdict.md

Expect to see: one verdict per arm, stated plainly, and the deviation notice.
"""

import json

import numpy as np
from sklearn.metrics import roc_auc_score

from common import COMMITMENT, RESULTS_DIR, ROOT, SEED, rel, write_json
from bootstrap_ci import CI_PERCENTILES, N_BOOTSTRAP, paired_indices

ARMS = [
    ("metrics.json", "preds_", "A", "gene expression (TCGA)"),
    ("metrics_ptbxl.json", "ptbxl_preds_", "C", "PTB-XL ECG"),
]


def sealed_comparison():
    """The quantum/classical pair named in the seal. Parsed, never assumed."""
    text = (COMMITMENT / "protocol.yaml").read_text()
    quantum = classical = None
    inside = False
    for line in text.splitlines():
        if line.startswith("primary_comparison:"):
            inside = True
            continue
        if inside:
            if line.startswith(" ") and ":" in line:
                key, value = line.strip().split(":", 1)
                if key == "quantum":
                    quantum = value.strip()
                elif key == "classical":
                    classical = value.strip()
            else:
                break
    if not quantum or not classical:
        raise SystemExit("could not read primary_comparison from the sealed protocol")
    return quantum, classical


def delta_interval(y, p_q, p_c, idx):
    """Paired bootstrap interval for AUROC(quantum) - AUROC(classical)."""
    deltas = []
    for row in idx:
        yb = y[row]
        if yb.min() == yb.max():
            continue
        deltas.append(roc_auc_score(yb, p_q[row]) - roc_auc_score(yb, p_c[row]))
    if not deltas:
        raise SystemExit("every resample was single-class -- check the labels")
    lo, hi = np.percentile(deltas, CI_PERCENTILES)
    return float(np.mean(deltas)), float(lo), float(hi), len(deltas)


def verdict_text(delta, lo, hi):
    """The sealed rule, applied. Lower is not better here; zero is the test."""
    if lo > 0:
        return ("quantum_advantage",
                f"The quantum arm is ahead by {delta:.4f} AUROC and the 95% "
                f"interval [{lo:.4f}, {hi:.4f}] excludes zero.")
    if hi < 0:
        return ("classical_ahead",
                f"The classical arm is ahead by {-delta:.4f} AUROC and the 95% "
                f"interval [{lo:.4f}, {hi:.4f}] excludes zero.")
    return ("no_significant_difference",
            f"The AUROC difference is {delta:.4f} with a 95% interval of "
            f"[{lo:.4f}, {hi:.4f}], which includes zero. Under the sealed "
            f"decision rule we report no significant difference.")


def load_preds(prefix, name):
    path = RESULTS_DIR / f"{prefix}{name}.npz"
    if not path.exists():
        return None
    d = np.load(path)
    return d["y"], d["p"]


def process(metrics_name, prefix, arm, dataset, quantum_name, classical_name):
    path = RESULTS_DIR / metrics_name
    if not path.exists():
        return None

    with open(path) as fh:
        metrics = json.load(fh)

    print(f"\nArm {arm} -- {dataset}")
    print(f"  sealed comparison: {quantum_name} minus {classical_name}")

    classical = load_preds(prefix, classical_name)
    if classical is None:
        print(f"  CANNOT COMPUTE: no predictions for {classical_name}")
        return None
    y, p_c = classical

    sealed = load_preds(prefix, quantum_name)
    idx = paired_indices(len(y))

    result = {
        "quantum": quantum_name,
        "classical": classical_name,
        "n_bootstrap": N_BOOTSTRAP,
        "paired": True,
        "seed": SEED,
    }

    if sealed is not None:
        delta, lo, hi, used = delta_interval(y, sealed[1], p_c, idx)
        code, sentence = verdict_text(delta, lo, hi)
        result.update({"computed": True, "delta_auroc": delta,
                       "delta_lo": lo, "delta_hi": hi, "verdict": code,
                       "statement": sentence, "resamples_used": used})
        print(f"  delta {delta:+.4f}  95% CI [{lo:.4f}, {hi:.4f}]  -> {code}")
        substitute = None
    else:
        print(f"  SEALED COMPARISON NOT COMPUTABLE: {quantum_name} was never "
              f"scored (the trainable circuit was cut).")
        result.update({
            "computed": False,
            "delta_auroc": None, "delta_lo": None, "delta_hi": None,
            "verdict": "not_computable_protocol_deviation",
            "statement": (
                f"The sealed comparison names {quantum_name}, which was never "
                f"scored because the trainable circuit was cut from the build. "
                f"The sealed test therefore has no result. This is a declared "
                f"deviation from commitment/protocol.yaml, which is unchanged."),
        })

        # The nearest honest comparison, clearly labelled as a substitution.
        fallback_name = "quantum_svm_fixed"
        fallback = load_preds(prefix, fallback_name)
        substitute = None
        if fallback is not None:
            delta, lo, hi, used = delta_interval(y, fallback[1], p_c, idx)
            code, sentence = verdict_text(delta, lo, hi)
            substitute = {
                "quantum": fallback_name,
                "classical": classical_name,
                "delta_auroc": delta, "delta_lo": lo, "delta_hi": hi,
                "verdict": code, "statement": sentence,
                "n_bootstrap": N_BOOTSTRAP, "paired": True, "seed": SEED,
                "note": ("NOT the sealed comparison. Reported because it is the "
                         "nearest test that can actually be run, and reporting "
                         "nothing would hide a computable result."),
            }
            print(f"  substitute ({fallback_name}): delta {delta:+.4f}  "
                  f"95% CI [{lo:.4f}, {hi:.4f}]  -> {code}")

    metrics["primary_comparison"] = result
    if substitute:
        metrics["substitute_comparison"] = substitute
    write_json(path, metrics)
    print(f"  written to {rel(path)}")

    return {"arm": arm, "dataset": dataset, "primary": result,
            "substitute": substitute, "metrics": metrics}


def write_verdict(results, quantum_name, classical_name):
    lines = [
        "# Verdict",
        "",
        "Written by `ml/src/significance.py`. Every number here comes from a "
        "metrics file in `artifacts/results/`; nothing is typed by hand.",
        "",
        "## The sealed decision rule",
        "",
        "> We claim an advantage ONLY if the 95% confidence interval of the "
        "AUROC difference excludes zero. Otherwise we report no significant "
        "difference.",
        "",
        f"Sealed comparison: `{quantum_name}` minus `{classical_name}`, "
        f"paired bootstrap, {N_BOOTSTRAP} resamples, seed {SEED}.",
        "",
    ]

    for r in results:
        p = r["primary"]
        lines += [f"## Arm {r['arm']} — {r['dataset']}", ""]
        if p["computed"]:
            lines += [p["statement"], ""]
        else:
            lines += [
                "**The sealed comparison has no result.**",
                "",
                p["statement"],
                "",
            ]
            if r["substitute"]:
                s = r["substitute"]
                lines += [
                    f"The nearest computable comparison, `{s['quantum']}` minus "
                    f"`{s['classical']}`, is reported instead and is **not** the "
                    "sealed test:",
                    "",
                    s["statement"],
                    "",
                ]

        rows = {m["name"]: m for m in r["metrics"]["models"]}
        lines += ["| Model | AUROC | 95% CI |", "|---|---|---|"]
        for name, m in rows.items():
            lo, hi = m.get("auroc_lo"), m.get("auroc_hi")
            ci = f"[{lo:.4f}, {hi:.4f}]" if lo is not None else "not computed"
            lines.append(f"| `{name}` | {m['auroc']:.4f} | {ci} |")
        lines.append("")

    lines += [
        "## What this does and does not prove",
        "",
        "The seal fixes the protocol before the results, so the comparison "
        "cannot have been chosen after seeing the numbers. It does not prove "
        "the models are good, that the datasets are representative, or that "
        "any of this is ready for clinical use. See `docs/LIMITATIONS.md`.",
        "",
        "`commitment/protocol.yaml` has not been edited. Where the build "
        "departed from it, the departure is stated above rather than absorbed.",
        "",
    ]

    out = ROOT / "docs" / "verdict.md"
    out.write_text("\n".join(lines))
    print(f"\nOK: wrote {rel(out)}")


def main() -> None:
    quantum_name, classical_name = sealed_comparison()
    print(f"Sealed primary_comparison: {quantum_name} minus {classical_name}")

    results = [x for x in
               (process(m, p, a, d, quantum_name, classical_name) for m, p, a, d in ARMS)
               if x]
    if not results:
        raise SystemExit(
            "No arm could be evaluated. Run the scoring stages and "
            "bootstrap_ci.py first.")

    write_verdict(results, quantum_name, classical_name)

    print("\nState the verdict plainly on the slide, including any deviation.")
    print("A null result is a valid finding. Do not edit commitment/protocol.yaml.")


if __name__ == "__main__":
    main()
