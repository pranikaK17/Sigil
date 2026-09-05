"""
Stage 5C -- QUBO panel selection, arm C (PTB-XL ECG).

    python ml/src/qubo_select_ptbxl.py

Picks 12 ECG markers from arm C's 121 candidates using the SAME optimiser as
arm A. Every piece of the maths -- strength, shared-failure overlap, the QUBO
build, simulated annealing, the 1-swap refinement, the greedy reference and
the stability re-solves -- is imported from qubo_select.py rather than copied,
so there is exactly one implementation of the objective in this repository and
the two arms cannot drift apart.

WHAT DIFFERS FROM ARM A. Arm A screens 20,531 features to 300 candidates first
and so reads screened.npz. Arm C starts with 120 features (plus the
missingness column), which is already smaller than arm A's candidate set, so
there is no screening stage and the selector reads data.npz directly. That is
the only difference; the objective and the solver are identical.

Reads  artifacts/clean/ptbxl/fold_k/data.npz   (run clean_ptbxl.py first)
       artifacts/folds/fold_manifest_ptbxl.json
Writes artifacts/panels/ptbxl_fold_k.json  and  ptbxl_fold_k.npz
       artifacts/panels/ptbxl_panel_summary.json

Expect to see: five fold lines, each choosing 12 markers, with the annealed
objective, the refined objective and the greedy reference reported side by
side. Lower is better. If refinement does most of the work, say so -- that is
the honest reading and it is what arm A shows too.
"""

import json

import numpy as np

from common import MANIFEST_PTBXL, PANELS_DIR, PTBXL_DIR, SEED, need_file, rel, write_json
from qubo_select import (ALPHA, BETA, NUM_READS, PANEL_SIZE, STABILITY_READS,
                         STABILITY_SEEDS, build_qubo, greedy, objective,
                         overlap_matrix, panel_lasso, panel_mrmr, rescale,
                         solve, strength_and_errors)


def main() -> None:
    manifest_path = need_file(MANIFEST_PTBXL, "python ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    PANELS_DIR.mkdir(parents=True, exist_ok=True)

    chosen_names_per_fold = []
    per_fold = []

    for k in range(manifest["n_folds"]):
        clean = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean_ptbxl.py"), allow_pickle=True)

        Xtr, ytr = clean["Xtr"], clean["ytr"]
        names = np.array([str(n) for n in clean["feature_names"]])
        # No screening on this arm, so a candidate's index IS its original
        # column index. Kept explicit so the JSON means the same thing on both
        # arms.
        orig_idx = np.arange(Xtr.shape[1])

        s, L = strength_and_errors(Xtr, ytr)
        O = overlap_matrix(L)
        sn, On, s_scale, o_scale = rescale(s, O)
        Q, gamma = build_qubo(sn, On)

        chosen, raw_obj, refined_obj = solve(Q, sn, On, seed=SEED, num_reads=NUM_READS)
        greedy_obj = objective(greedy(sn, On), sn, On)

        freq = np.zeros(s.size, dtype=int)
        for t in range(STABILITY_SEEDS):
            panel_t, _, _ = solve(Q, sn, On, seed=SEED + 1 + t, num_reads=STABILITY_READS)
            for i in panel_t:
                freq[i] += 1

        chosen_freq = freq[chosen]
        naive_top12 = sorted(int(i) for i in np.argsort(s)[::-1][:PANEL_SIZE])

        alternatives = {
            "mrmr_12": panel_mrmr(s, Xtr),
            "lasso_12": panel_lasso(Xtr, ytr),
            "random_12": sorted(int(i) for i in
                                np.random.default_rng(SEED + k).choice(s.size, PANEL_SIZE, replace=False)),
            "naive_top12": naive_top12,
        }

        payload = {
            "arm": "C",
            "fold": k,
            "selected": [int(v) for v in orig_idx[chosen]],
            "selected_names": [names[i] for i in chosen],
            "selected_screened_idx": [int(i) for i in chosen],
            "stability": {names[i]: int(freq[i]) for i in chosen},
            "stability_seeds": STABILITY_SEEDS,
            "n_input": int(Xtr.shape[1]),
            "n_screened": int(Xtr.shape[1]),
            "screening": "none -- arm C selects from all candidates directly",
            "n_selected": PANEL_SIZE,
            "strength": {names[i]: float(s[i]) for i in chosen},
            "mean_pairwise_overlap": float(O[np.ix_(chosen, chosen)].sum()
                                           / (PANEL_SIZE * (PANEL_SIZE - 1))),
            "naive_top12_mean_overlap": float(O[np.ix_(naive_top12, naive_top12)].sum()
                                              / (PANEL_SIZE * (PANEL_SIZE - 1))),
            "alternatives": {name: [names[i] for i in idx] for name, idx in alternatives.items()},
            "alternatives_screened_idx": {name: idx for name, idx in alternatives.items()},
            "objective": {
                "alpha": ALPHA, "beta": BETA, "gamma": gamma,
                "num_reads": NUM_READS,
                "solver": "neal.SimulatedAnnealingSampler + 1-swap refinement",
                "raw_anneal": raw_obj,
                "refined": refined_obj,
                "greedy_reference": greedy_obj,
                "units": "rescaled: strength / max(s), overlap / p95(O)",
                "strength_scale": s_scale, "overlap_scale": o_scale,
            },
            "fitted_on": "training rows only",
            "seed": SEED,
        }
        write_json(PANELS_DIR / f"ptbxl_fold_{k}.json", payload)

        np.savez_compressed(
            PANELS_DIR / f"ptbxl_fold_{k}.npz",
            chosen=np.array(chosen), overlap=O, strength=s,
            frequency=freq, seed=SEED,
        )

        print(f"fold {k}: chose {len(chosen)} markers  "
              f"(mean shared-failure {payload['mean_pairwise_overlap']:.3f} "
              f"vs {payload['naive_top12_mean_overlap']:.3f} for naive top-12)")
        print(f"         objective: anneal {raw_obj:.2f} -> refined {refined_obj:.2f}  "
              f"(greedy reference {greedy_obj:.2f}; lower is better)")
        print(f"         stability over {STABILITY_SEEDS} seeds: "
              f"median {int(np.median(chosen_freq))}/{STABILITY_SEEDS}, "
              f"min {int(chosen_freq.min())}, max {int(chosen_freq.max())}")

        chosen_names_per_fold.append(set(payload["selected_names"]))
        per_fold.append({
            "fold": k,
            "selected_names": payload["selected_names"],
            "stability_median": int(np.median(chosen_freq)),
            "raw_anneal_objective": raw_obj,
            "refined_objective": refined_obj,
            "greedy_reference_objective": greedy_obj,
            "mean_pairwise_overlap": payload["mean_pairwise_overlap"],
            "naive_top12_mean_overlap": payload["naive_top12_mean_overlap"],
        })

    pairs = [len(a & b) for i, a in enumerate(chosen_names_per_fold)
             for b in chosen_names_per_fold[i + 1:]]
    print(f"\npanel agreement between folds: {min(pairs)}-{max(pairs)} of "
          f"{PANEL_SIZE} markers shared")

    write_json(PANELS_DIR / "ptbxl_panel_summary.json", {
        "arm": "C",
        "panel_size": PANEL_SIZE, "seed": SEED,
        "alpha": ALPHA, "beta": BETA, "num_reads": NUM_READS,
        "stability_seeds": STABILITY_SEEDS,
        "cross_fold_overlap_min": int(min(pairs)),
        "cross_fold_overlap_max": int(max(pairs)),
        "folds": per_fold,
    })
    print(f"OK: wrote {rel(PANELS_DIR)}/ptbxl_fold_*.json and ptbxl_fold_*.npz")


if __name__ == "__main__":
    main()
