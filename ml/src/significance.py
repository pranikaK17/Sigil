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
    ("metrics_parkinsons.json", "parkinsons_preds_", "B", "Parkinson's voice"),
    ("metrics_ptbxl.json", "ptbxl_preds_", "C", "PTB-XL ECG"),
    ("metrics_brca.json", "brca_preds_", "D", "breast cancer subtype (TCGA)"),
]

# Caveats printed immediately under an arm's heading, before its numbers.
# An arm whose result cannot be read at face value must say so where the
# result is, not in a different file the reader may not open.
ARM_CAVEATS = {
    "D": (
        "**Parked as future work, and not served by the backend.** The label "
        "here is the PAM50 Luminal A/B call, which is produced by an "
        "expression classifier — so predicting it from expression is partly "
        "circular. This is not train/test leakage: the folds are "
        "patient-grouped and the permutation control passes (0.8216 real → "
        "0.4958 permuted). But the \"ground truth\" is an algorithm reading "
        "the same numbers the model reads, so these numbers may be quoted "
        "only as a **panel-compression** benchmark — can 12 genes reproduce a "
        "50-gene clinical call — and never as independent discovery.\n\n"
        "Arm D is also **not in `commitment_addendum/`**, has no data card and "
        "has no row in `docs/PITCH.md`'s registry, so nothing checks these "
        "numbers. Do not put them on a slide. See `docs/brca_label_audit.md` "
        "for the five candidate labels and the one that is fully defensible."
    ),
}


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


def best_classical_context(metrics, prefix, y, idx, margin=None):
    """How the quantum arm ranks against EVERY classical model, not just the
    sealed comparator.

    The sealed rule names one classical model. Beating that one model is what
    the rule tests, but it is not the same as being the best model, and
    reporting the first as though it were the second is the easiest way to
    lose credibility in questioning.
    """
    models = {m["name"]: m for m in metrics.get("models", [])}
    quantum = [m for m in models.values() if m.get("family") == "quantum"]
    if not quantum:
        return None
    q = max(quantum, key=lambda m: m["auroc"])

    classical = [m for m in models.values()
                 if m.get("family") == "classical" and m["name"] != "dummy"]
    if not classical:
        return None
    best = max(classical, key=lambda m: m["auroc"])

    ranked = sorted(models.values(), key=lambda m: -m["auroc"])
    rank = [m["name"] for m in ranked].index(q["name"]) + 1

    delta = best["auroc"] - q["auroc"]
    out = {
        "quantum": q["name"],
        "quantum_auroc": q["auroc"],
        "quantum_rank": rank,
        "n_models": len(ranked),
        "best_classical": best["name"],
        "best_classical_auroc": best["auroc"],
        "delta_vs_quantum": delta,
        "beats_quantum": delta > 0,
        "ranking": [{"name": m["name"], "auroc": m["auroc"],
                     "family": m.get("family")} for m in ranked],
    }

    # How the best classical model's lead compares to the margin just computed.
    # Passed in rather than read back out of `metrics`, because at this point
    # this run's primary_comparison has NOT been written yet -- reading it here
    # returned the PREVIOUS run's value, or None, and None then blew up the
    # format string below.
    out["ratio"] = (delta / margin) if margin else None

    preds = load_preds(prefix, best["name"])
    qpreds = load_preds(prefix, q["name"])
    if preds is not None and qpreds is not None:
        d, lo, hi, _ = delta_interval(y, qpreds[1], preds[1], idx)
        code, sentence = verdict_text(d, lo, hi)
        out["quantum_minus_best_classical"] = {
            "delta_auroc": d, "delta_lo": lo, "delta_hi": hi,
            "verdict": code, "statement": sentence,
        }
    return out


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

    # CONTEXT THE DECISION RULE DOES NOT CAPTURE.
    # The sealed rule compares the quantum arm against ONE named classical
    # model. If some other classical model beats the quantum arm by more than
    # the quantum arm beat its comparator, "advantage" is technically true of
    # the sealed test and misleading as a headline. Judges will find this in
    # seconds, so the script finds it first.
    fresh_margin = (result.get("delta_auroc")
                    or (substitute or {}).get("delta_auroc"))
    context = best_classical_context(metrics, prefix, y, idx, margin=fresh_margin)
    if context:
        metrics["best_classical_context"] = context
        if context["beats_quantum"]:
            ratio = context.get("ratio")
            tail = (f" -- {ratio:.1f}x the sealed margin." if ratio
                    else " -- the sealed margin is zero, so no ratio applies.")
            print(f"  CONTEXT: {context['best_classical']} scores "
                  f"{context['best_classical_auroc']:.4f}, ahead of the quantum "
                  f"arm by {context['delta_vs_quantum']:+.4f}{tail}")
            print("  A quantum-advantage headline is NOT defensible here.")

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
        "### Which arms were actually pre-registered",
        "",
        "**Arm A only.** `commitment/protocol.yaml` was sealed on 2026-09-02, "
        "before any model was fitted, and it names `task: BRCA_vs_rest` and "
        "`dataset: uci_401` explicitly — it covers arm A and nothing else. "
        "Arm A returned a null result.",
        "",
        "Arm D is in neither file. It is built and scored but parked as "
        "future work; see its section below.",
        "",
        "Arms B and C were run under the same decision rule, but that rule was "
        "recorded for them **after** their results existed, in "
        "`commitment_addendum/protocol_addendum_arms.yaml` "
        "(written 2026-09-06, hashed separately). That hash proves the record "
        "has not been edited since; it does **not** prove the record predates "
        "the results, because it does not. Arms B and C are exploratory "
        "extensions and must not be described as pre-registered.",
        "",
        "The two files are sealed separately and deliberately: merging them "
        "would change `commitment/`'s digest and break the one seal that "
        "genuinely predates its results.",
        "",
    ]

    for r in results:
        p = r["primary"]
        lines += [f"## Arm {r['arm']} — {r['dataset']}", ""]
        if r["arm"] in ARM_CAVEATS:
            lines += [ARM_CAVEATS[r["arm"]], ""]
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

        ctx = r["metrics"].get("best_classical_context")
        if ctx and ctx["beats_quantum"]:
            lines += [
                "### This is not a quantum-advantage result",
                "",
                f"The sealed rule compares the quantum arm against one named "
                f"classical model. On this arm `{ctx['quantum']}` ranks "
                f"**{ctx['quantum_rank']} of {ctx['n_models']}**, and "
                f"`{ctx['best_classical']}` scores {ctx['best_classical_auroc']:.4f} "
                f"against the quantum arm's {ctx['quantum_auroc']:.4f} — a lead of "
                f"{ctx['delta_vs_quantum']:+.4f}"
                + (f", about {ctx['ratio']:.0f}x the sealed margin."
                   if ctx.get("ratio") else "."),
                "",
                "Passing the sealed test against that one comparator is what the "
                "protocol asked. It is not the same as being the best model, and "
                "reporting it as though it were would not survive questioning.",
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
        "It also does not prove anything about arms B and C's timing. Only "
        "arm A's protocol predates its results. If asked which results were "
        "pre-registered, the answer is: arm A, and arm A found no difference.",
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
